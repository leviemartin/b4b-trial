# b4b-trial (throwaway repo for the B4b lane trials)

A tiny Python app with made-up data only: two made-up users and their test scores. Public, holds nothing personal. Delete after the trials.

- Test command: `python3 -m pytest -q`. Needs Python 3.12 and pytest, nothing else. The tests never reach the internet (`tests/conftest.py`). On GitHub, `.github/workflows/checks.yml` runs the suite as the check `tests` on every push and pull request and keeps its JUnit output as the artifact `junit`; `.github/workflows/scenario-report.yml` runs main's `tools/scenario_report/` (a copy from `~/AI/scripts/scenario-report/`; never edit it here) on pull requests from `task/` branches.
- Layout: `app/stats.py` (mean, median), `app/messages.py` (the empty-list messages), `app/pages.py` (the stats and results pages, rendered from `templates/` with `static/app.css`), `app/auth/session.py` (who is logged in), `app/results.py` (a user's results, read through `app/db.py`), `migrations/` (applied in order by `python3 -m app.db [database]`), `data/app.sqlite` (made-up rows for both users).
- Rule: No user ever sees another user's results, whatever their role.
- Security paths: `app/auth/`, `app/results.py`, `app/db.py`, `migrations/`.
- High-risk paths: `app/auth/`, `app/db.py`, `migrations/`, `scripts/deploy.sh`.
- Dependency audit: none configured. No threat model.
- Backup: `scripts/backup.sh [database]` copies it to `backups/<time>.sqlite` beside the scripts' folder. Restore, as a rehearsal: `scripts/restore.sh <backup> <empty folder>` (refuses a folder that is not empty; never touches the database in use). In the live folder, run its own copies: `~/tmp/b4b-trial-live/scripts/backup.sh` backs up the live database.
- Deploy: `scripts/deploy.sh` copies the code to `~/tmp/b4b-trial-live`, keeps the live data, and applies any new migration to the live database. Live check: `python3 scripts/smoke.py` (imports the deployed copy and renders the stats page).
- Screenshot: `python3 scripts/preview.py <folder outside the repo>` writes both pages for both users as HTML with the stylesheet; open them with Playwright CLI as `file://` (`~/AI/skills/playwright-cli/SKILL.md`). Screenshots never go into git.
- Default branch: main. Changes land only through a pull request that Martin approves.
