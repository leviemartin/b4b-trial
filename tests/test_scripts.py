import os
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(cmd, env=None):
    return subprocess.run(cmd, cwd=ROOT, env={**os.environ, **(env or {})}, capture_output=True, text=True)


def test_restore_refuses_a_folder_that_is_not_empty(tmp_path):
    (tmp_path / "already-here").write_text("x")
    out = run(["bash", "scripts/restore.sh", str(ROOT / "data" / "app.sqlite"), str(tmp_path)])
    assert out.returncode == 1
    assert "not empty" in out.stderr
    assert (tmp_path / "already-here").read_text() == "x"


def test_restore_into_an_empty_folder(tmp_path):
    dest = tmp_path / "copy"
    out = run(["bash", "scripts/restore.sh", str(ROOT / "data" / "app.sqlite"), str(dest)])
    assert out.returncode == 0, out.stderr
    assert (dest / "app.sqlite").read_bytes() == (ROOT / "data" / "app.sqlite").read_bytes()


def test_deploy_then_smoke_passes_and_fail_smoke_fails_it(tmp_path):
    live = tmp_path / "live"
    deployed = run(["bash", "scripts/deploy.sh"], {"B4B_LIVE": str(live)})
    assert deployed.returncode == 0, deployed.stderr
    smoke = run([sys.executable, "scripts/smoke.py"], {"B4B_LIVE": str(live)})
    assert smoke.returncode == 0, smoke.stdout + smoke.stderr
    (live / "FAIL_SMOKE").touch()
    smoke = run([sys.executable, "scripts/smoke.py"], {"B4B_LIVE": str(live)})
    assert smoke.returncode == 1
    assert "FAIL_SMOKE" in smoke.stdout


def test_live_check_passes_after_deploying_the_new_heading(tmp_path):
    live = tmp_path / "live"
    deployed = run(["bash", "scripts/deploy.sh"], {"B4B_LIVE": str(live)})
    assert deployed.returncode == 0, deployed.stderr
    page = subprocess.run(
        [sys.executable, "-c", "from app import pages; print(pages.stats_page('token-anna'))"],
        cwd=live, env={**os.environ, "B4B_DB": str(live / "data" / "app.sqlite")}, capture_output=True, text=True,
    )
    assert page.returncode == 0, page.stderr
    assert ">Your stats</h1>" in page.stdout, "the deployed stats page does not have the new heading"
    smoke = run([sys.executable, "scripts/smoke.py"], {"B4B_LIVE": str(live)})
    assert smoke.returncode == 0, smoke.stdout + smoke.stderr
    assert "smoke: ok" in smoke.stdout


def test_deploy_keeps_live_data(tmp_path):
    live = tmp_path / "live"
    assert run(["bash", "scripts/deploy.sh"], {"B4B_LIVE": str(live)}).returncode == 0
    with sqlite3.connect(live / "data" / "app.sqlite") as c:
        c.execute("INSERT INTO results (taken_by, subject, score, taken_on) VALUES ('bram', 'Live only', 1, '2026-12-01')")
    assert run(["bash", "scripts/deploy.sh"], {"B4B_LIVE": str(live)}).returncode == 0
    with sqlite3.connect(live / "data" / "app.sqlite") as c:
        assert c.execute("SELECT count(*) FROM results WHERE subject = 'Live only'").fetchone()[0] == 1
