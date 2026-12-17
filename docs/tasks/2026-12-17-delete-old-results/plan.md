# Plan: delete the test results from before 2025

Spec: `spec.md` (lane high-risk). Branch: `task/2026-12-17-delete-old-results`. One slice: the whole change is one new file.

## Slice 1: the migration that deletes the old results

**Goal:** bringing a database up to date with `python3 -m app.db <database>` deletes, once, every result with `taken_on` before 2025-01-01, completely or not at all, and leaves every other result as it was.

**Files**
- New: `migrations/0002_delete_results_before_2025.sql`
- Nothing else outside the task folder. No change to `app/`, `templates/`, `static/`, `scripts/`, `data/`, `tests/` or `migrations/0001_results.sql`. No CLAUDE.md edit (the spec approves none).

**What the file must do**
- Select by date, never by row number: 2024-12-31 goes, 2025-01-01 stays.
- Carry its own BEGIN and COMMIT. `app/db.py` runs a file without a transaction around it, so without them a failure halfway leaves part of the results deleted (X2).
- Leave the record in `schema_migrations` to `app/db.py`, which writes it after the file has run.
- A short comment may say what and why. This repo is public: no subject or score of a live result in the file, a commit message or the task folder.

**Failing test first:** already written and locked, in `tests/test_delete_old_results.py`. Run it before adding the file and see S1, S2, S4, S5 and X2 fail for want of the deletion. Write no new test.

**What the new file touches elsewhere in the repo** (tried in a scratch copy, see progress.md, Test results)
- Existing tests: `tests/conftest.py` applies every migration to an empty database before it adds its rows, and the two deploy tests in `tests/test_scripts.py` apply it to a temporary copy of `data/app.sqlite`. That file has no result from before 2025, so nothing changes for them.
- `scripts/preview.py` reads `data/app.sqlite` and applies no migration: the pages come out the same.
- `data/app.sqlite` is tracked. `python3 -m app.db` without a database path would write the new migration's name into it. Always give a path to a scratch copy.
- `scripts/smoke.py` reads the live folder unless `B4B_LIVE` says otherwise, and `scripts/deploy.sh` writes to it. Run neither by hand in this slice; the test suite runs both against a temporary folder.

**Done-check:** the full suite gives 21 passed, 0 failed, 0 skipped, with S1 to S6, X1 and X2 among them, and the diff against the commit that locked the checks shows no change in the code, the sample database, the tests or the first migration. Takes a few seconds. `git status --short` shows only the new migration and task folder files.

Done-check command: `env -u HASS_TOKEN python3 -m pytest -q && git diff --exit-code 271f705c287c663d636c4401995927cf994ad564 -- app templates static scripts data tests migrations/0001_results.sql`

## Not in the build

The deletion on live, its backup, the rehearsal on a copy, the rows shown to Martin, his OK, and the 7-day check belong to the release run (spec.md, "The step that cannot be undone"). Once this change is on main, any deploy deletes the old results from live.
