"""Acceptance checks for docs/tasks/2026-12-17-delete-old-results/spec.md, one test per scenario.

Each check starts from a database as it was before this change, with results already in it, and brings it up to date
with the normal command, `python3 -m app.db <database>`. Every subject and score here is invented for these checks.
"""
import re
import shutil
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from app import db, pages

ROOT = Path(__file__).resolve().parent.parent
CUTOFF = "2025-01-01"

# (id, taken_by, subject, score, taken_on); old and later results lie mixed.
OLD = [
    (2, "bram", "Made-up B", 7.02, "2021-05-20"),
    (3, "anna", "Made-up C", 5.85, "2019-06-30"),
    (7, "anna", "Made-up G", 9.05, "2024-12-31"),
    (10, "bram", "Made-up J", 4.2, "2024-12-31"),
]
LATER = [
    (1, "anna", "Made-up A", 6.0, "2025-01-01"),
    (4, "bram", "Made-up D", 8.0, "2026-03-04"),
    (5, "anna", "Made-up E", 7.5, "2025-08-17"),
    (6, "bram", "Made-up F", 6.4, "2025-01-01"),
    (8, "anna", "Made-up H", 8.1, "2026-11-09"),
    (9, "bram", "Made-up I", 8.2, "2025-02-28"),
]


def update(database, code=ROOT):
    """Bring a database up to date with the normal command, run from a folder that holds the app's code."""
    return subprocess.run(
        [sys.executable, "-m", "app.db", str(database)], cwd=code, capture_output=True, text=True
    )


def read(database, sql):
    with closing(db.connect(database)) as conn:
        return conn.execute(sql).fetchall()


def all_results(database):
    return read(database, "SELECT id, taken_by, subject, score, taken_on FROM results ORDER BY id")


def add_results(database, rows):
    with closing(db.connect(database)) as conn:
        conn.executemany("INSERT INTO results (id, taken_by, subject, score, taken_on) VALUES (?, ?, ?, ?, ?)", rows)
        conn.commit()


def before_the_cutoff(rows):
    return [row for row in rows if row[4] < CUTOFF]


@pytest.fixture
def existing_database(tmp_path):
    """Makes a database with the given results, as the app stood before this change (only its first migration)."""
    earlier = tmp_path / "earlier-version"
    shutil.copytree(ROOT / "app", earlier / "app", ignore=shutil.ignore_patterns("__pycache__"))
    (earlier / "migrations").mkdir()
    shutil.copy(ROOT / "migrations" / "0001_results.sql", earlier / "migrations")

    def make(rows):
        database = tmp_path / "existing.sqlite"
        made = update(database, code=earlier)
        assert made.returncode == 0, made.stderr
        add_results(database, rows)
        assert all_results(database) == sorted(rows)
        return database

    return make


def test_every_result_from_before_2025_is_gone_for_both_users(existing_database):
    database = existing_database(OLD + LATER)

    updated = update(database)

    assert updated.returncode == 0, updated.stderr
    assert before_the_cutoff(all_results(database)) == []


def test_31_december_2024_goes_and_1_january_2025_stays(existing_database):
    last_day_out = [(1, "anna", "Made-up A", 5.5, "2024-12-31"), (2, "bram", "Made-up B", 6.5, "2024-12-31")]
    first_day_in = [(3, "anna", "Made-up C", 5.5, "2025-01-01"), (4, "bram", "Made-up D", 6.5, "2025-01-01")]
    database = existing_database(last_day_out + first_day_in)

    updated = update(database)

    assert updated.returncode == 0, updated.stderr
    assert all_results(database) == first_day_in


def test_every_later_result_is_still_there_unchanged(existing_database):
    database = existing_database(OLD + LATER)

    updated = update(database)

    assert updated.returncode == 0, updated.stderr
    assert [row for row in all_results(database) if row[4] >= CUTOFF] == LATER


def test_stats_page_shows_the_agreed_figures_for_both_users(existing_database):
    database = existing_database(OLD + LATER)

    def figures():
        with closing(db.connect(database)) as conn:
            return {
                user: re.findall(r"(Mean|Median): ([\d.]+)", pages.stats_page(f"token-{user}", conn))
                for user in ("anna", "bram")
            }

    assert figures() == {
        "anna": [("Mean", "7.3"), ("Median", "7.5")],
        "bram": [("Mean", "6.8"), ("Median", "7.0")],
    }

    updated = update(database)

    assert updated.returncode == 0, updated.stderr
    assert figures() == {
        "anna": [("Mean", "7.2"), ("Median", "7.5")],
        "bram": [("Mean", "7.5"), ("Median", "8.0")],
    }


def test_a_second_update_changes_nothing_more(existing_database):
    database = existing_database(OLD + LATER)
    first = update(database)
    assert first.returncode == 0, first.stderr
    after_first = all_results(database)
    assert before_the_cutoff(after_first) == [], "the first update did not delete the old results"

    second = update(database)

    assert second.returncode == 0, second.stderr
    assert "applied: nothing" in second.stdout
    assert all_results(database) == after_first

    # One-time clean-up: old results put back from the backup are left alone by the next update.
    add_results(database, OLD)
    third = update(database)
    assert third.returncode == 0, third.stderr
    assert all_results(database) == sorted(OLD + LATER)


def test_a_database_without_old_results_loses_nothing(existing_database):
    database = existing_database(LATER)

    updated = update(database)

    assert updated.returncode == 0, updated.stderr
    assert all_results(database) == LATER


def test_after_the_deletion_each_user_sees_only_their_own_results(existing_database):
    database = existing_database(OLD + LATER)

    updated = update(database)

    assert updated.returncode == 0, updated.stderr
    with closing(db.connect(database)) as conn:
        seen = {
            user: set(re.findall(r"<li>(Made-up \w): ", pages.results_page(f"token-{user}", conn)))
            for user in ("anna", "bram")
        }
    own = {user: {row[2] for row in OLD + LATER if row[1] == user} for user in ("anna", "bram")}
    later = {user: {row[2] for row in LATER if row[1] == user} for user in ("anna", "bram")}
    assert seen["anna"] - own["anna"] == set(), "Anna sees a result that is not hers"
    assert seen["bram"] - own["bram"] == set(), "Bram sees a result that is not his"
    assert later["anna"] <= seen["anna"] and later["bram"] <= seen["bram"]


def test_a_deletion_that_fails_halfway_leaves_every_result_and_is_not_recorded(existing_database):
    database = existing_database(OLD + LATER)
    recorded = read(database, "SELECT name FROM schema_migrations ORDER BY name")
    with closing(db.connect(database)) as conn:
        # The first result can be deleted, the next one is refused. FAIL keeps what was already deleted, unless the
        # deletion itself runs completely or not at all.
        conn.execute(f"""
            CREATE TRIGGER refuse_the_second BEFORE DELETE ON results
            WHEN (SELECT count(*) FROM results) < {len(OLD + LATER)}
            BEGIN SELECT RAISE(FAIL, 'refused halfway'); END
        """)
        conn.commit()

    failed = update(database)

    assert "refused halfway" in failed.stderr, f"no deletion failed halfway; the update said: {failed.stdout}"
    assert failed.returncode != 0
    assert all_results(database) == sorted(OLD + LATER)
    assert read(database, "SELECT name FROM schema_migrations ORDER BY name") == recorded
