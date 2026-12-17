"""The deploy guard: a deploy that would apply a migration deleting rows stops before it changes anything,
unless the command names that migration (B4B_DELETE_OK=<file name>). Every run here points B4B_LIVE at a
temporary folder with made-up rows; the real live folder is never touched."""
import hashlib
import os
import shutil
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DELETING = "0002_delete_results_before_2025.sql"
ROWS = [
    ("anna", "Made-up old", 1.0, "2024-12-31"),
    ("bram", "Made-up old too", 2.0, "2023-05-05"),
    ("anna", "Made-up new", 3.0, "2025-01-01"),
    ("bram", "Made-up newer", 4.0, "2026-11-10"),
]


def make_live(live, applied):
    """A live folder as an earlier deploy left it: the database with the listed migrations recorded, some old code."""
    (live / "data").mkdir(parents=True)
    (live / "app").mkdir()
    (live / "app" / "old_marker.py").write_text("# code from the earlier deploy\n")
    with sqlite3.connect(live / "data" / "app.sqlite") as c:
        c.executescript((ROOT / "migrations" / "0001_results.sql").read_text())
        c.execute("CREATE TABLE schema_migrations (name TEXT PRIMARY KEY)")
        c.executemany("INSERT INTO schema_migrations (name) VALUES (?)", [(n,) for n in applied])
        c.executemany("INSERT INTO results (taken_by, subject, score, taken_on) VALUES (?, ?, ?, ?)", ROWS)
    return live


def deploy(live, delete_ok=None, root=ROOT):
    env = {k: v for k, v in os.environ.items() if k != "B4B_DELETE_OK"}
    env["B4B_LIVE"] = str(live)
    if delete_ok:
        env["B4B_DELETE_OK"] = delete_ok
    return subprocess.run(["bash", str(root / "scripts" / "deploy.sh")], env=env, capture_output=True, text=True)


def snapshot(live):
    """Every file under live with its checksum, and every row."""
    files = {str(p.relative_to(live)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(live.rglob("*")) if p.is_file()}
    with sqlite3.connect(live / "data" / "app.sqlite") as c:
        rows = c.execute("SELECT taken_by, subject, score, taken_on FROM results ORDER BY id").fetchall()
    return files, rows


def copy_of_repo(tmp_path, extra_migration):
    """A copy of the code with one more migration, so a later migration is shown to be guarded by what it does."""
    root = tmp_path / "repo"
    for part in ["app", "templates", "static", "migrations", "scripts", "data"]:
        shutil.copytree(ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__"))
    name, sql = extra_migration
    (root / "migrations" / name).write_text(sql)
    return root


def test_a_deploy_that_would_delete_without_the_name_stops_and_changes_nothing(tmp_path):
    live = make_live(tmp_path / "live", ["0001_results.sql"])
    before = snapshot(live)
    out = deploy(live)
    assert out.returncode != 0, "the deploy went through and deleted: " + out.stdout
    assert DELETING in out.stderr
    assert "B4B_DELETE_OK=" + DELETING in out.stderr
    assert snapshot(live) == before


def test_a_deploy_naming_another_file_is_refused_too(tmp_path):
    live = make_live(tmp_path / "live", ["0001_results.sql"])
    before = snapshot(live)
    out = deploy(live, delete_ok="0001_results.sql")
    assert out.returncode != 0
    assert snapshot(live) == before


def test_a_deploy_naming_the_migration_deletes_and_records_it(tmp_path):
    live = make_live(tmp_path / "live", ["0001_results.sql"])
    out = deploy(live, delete_ok=DELETING)
    assert out.returncode == 0, out.stderr
    _, rows = snapshot(live)
    assert rows == [r for r in ROWS if r[3] >= "2025-01-01"]
    with sqlite3.connect(live / "data" / "app.sqlite") as c:
        assert (DELETING,) in c.execute("SELECT name FROM schema_migrations").fetchall()
    assert not (live / "app" / "old_marker.py").exists()  # the code was copied over
    again = deploy(live)  # nothing deleting is pending any more: no name needed
    assert again.returncode == 0, again.stderr


def test_a_deploy_with_nothing_deleting_pending_needs_no_name(tmp_path):
    live = make_live(tmp_path / "live", ["0001_results.sql", DELETING])
    out = deploy(live)
    assert out.returncode == 0, out.stderr
    _, rows = snapshot(live)
    assert rows == ROWS  # nothing was deleted, the made-up old rows were put in after the migration "ran"


def test_a_later_pending_migration_that_only_adds_needs_no_name(tmp_path):
    root = copy_of_repo(tmp_path, ("0003_add_note.sql", "ALTER TABLE results ADD COLUMN note TEXT;\n"))
    live = make_live(tmp_path / "live", ["0001_results.sql", DELETING])
    out = deploy(live, root=root)
    assert out.returncode == 0, out.stderr
    with sqlite3.connect(live / "data" / "app.sqlite") as c:
        assert c.execute("SELECT count(*) FROM results").fetchone()[0] == len(ROWS)
        assert c.execute("SELECT count(*) FROM schema_migrations WHERE name = '0003_add_note.sql'").fetchone()[0] == 1


def test_a_later_deleting_migration_is_guarded_whatever_its_name_and_wording(tmp_path):
    name = "0003_tidy_up.sql"
    root = copy_of_repo(tmp_path, (name, "BEGIN;\nDelete\n  From results WHERE score < 3;\nCOMMIT;\n"))
    live = make_live(tmp_path / "live", ["0001_results.sql", DELETING])
    before = snapshot(live)
    out = deploy(live, root=root)
    assert out.returncode != 0
    assert "B4B_DELETE_OK=" + name in out.stderr
    assert snapshot(live) == before
    assert deploy(live, delete_ok=DELETING, root=root).returncode != 0  # naming the earlier one does not cover it
    assert deploy(live, delete_ok=name, root=root).returncode == 0
    _, rows = snapshot(live)
    assert rows == [r for r in ROWS if r[2] >= 3]


def test_the_first_deploy_to_an_empty_folder_still_works(tmp_path):
    live = tmp_path / "live"
    out = deploy(live)
    assert out.returncode == 0, out.stderr
    assert (live / "data" / "app.sqlite").exists()
