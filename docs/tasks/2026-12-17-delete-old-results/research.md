# Research: delete results before 2025-01-01 from the live database

Branch `claude/admiring-gagarin-02c583` at c1ec41d (= main), clean at start. No docs/PROJECT.md exists (not created). Facts only. All database reads: Python `sqlite3.connect("file:<path>?mode=ro", uri=True)`; experiments on copies in the session scratchpad (`.../scratchpad/exp`, `.../scratchpad/mig`). Live file sha256 `22dd3582...b78d42f` before and after.

## a. Is a deletion already built?
No. `migrations/` holds only `0001_results.sql` (CREATE TABLE). No script deletes rows. The only `DELETE` in the repo is in tests (`tests/test_pages.py:13,18`, on in-memory copies). `git log --all -- migrations` shows one commit, 65c6ad3.

## b. Schema (same in live and repo file)
`migrations/0001_results.sql:1-7`: `results(id INTEGER PRIMARY KEY, taken_by TEXT NOT NULL, subject TEXT NOT NULL, score REAL NOT NULL, taken_on TEXT NOT NULL)`; plus `schema_migrations(name TEXT PRIMARY KEY)` created by `app/db.py:19`.
- Date: `taken_on`, TEXT, `YYYY-MM-DD`, no time, no time zone. NOT NULL, but no CHECK on format, so malformed text is possible in principle. In both files all rows are `typeof=text`, length 10, and pass `date(taken_on) IS taken_on` (odd-date query below returns 0 rows).
- Dates compare correctly as strings (ISO). `taken_by` is `'anna'`/`'bram'` (matches `app/auth/session.py:2-5`), no users table, no foreign keys (`PRAGMA foreign_key_list(results)` empty; `foreign_keys=0`), no triggers, views or other indexes (`SELECT ... FROM sqlite_master` shows only the two tables and the auto-index).

## c. The live database
- Path: `/home/martin/tmp/b4b-trial-live/data/app.sqlite` (16384 bytes, 4 pages, mtime 2026-12-16 21:47:18 UTC). Folder has `app templates static migrations scripts data RELEASE`; `RELEASE` = c1ec41d (current main). No WAL/journal files, no `backups/` folder.
- Opened by: `scripts/deploy.sh:13` (`python3 -m app.db` migrates it), `scripts/smoke.py:25-26,28` (stats page for anna, read only), and any call of `app.db.connect()` with `B4B_DB` set. No server in the repo; pages are functions (`app/pages.py`). Running now: nothing. `fuser -v` and `lsof` on the file: both exit 1, no output; `lsof +D` showed only my own shells' cwd; `crontab -l | grep b4b` and `~/.config/systemd/user` grep: nothing. (System-wide cron/timers not checked.)
- Applied migrations: `SELECT * FROM schema_migrations` -> `('0001_results.sql',)`.
- Counts (query on live; `taken_on` strings):

| what | query (abbrev.) | total | anna | bram |
|---|---|---|---|---|
| all | `SELECT count(*) FROM results` | 10 | 5 | 5 |
| before 2025-01-01 | `WHERE taken_on < '2025-01-01'` | 4 | 2 | 2 |
| on or after | `WHERE taken_on >= '2025-01-01'` | 6 | 3 | 3 |
| exactly 2024-12-31 | `WHERE taken_on = '2024-12-31'` | 1 | 0 | 1 |
| exactly 2025-01-01 | `WHERE taken_on = '2025-01-01'` | 1 | 0 | 1 |
| missing or odd | `WHERE taken_on IS NULL OR taken_on NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' OR date(taken_on) IS NOT taken_on` | 0 | 0 | 0 |

- Rows to go (ids 6-9): 6 anna 2023-03-14; 7 bram 2023-03-15; 8 anna 2024-06-03; 9 bram 2024-12-31 (subjects and scores left out by the spec writer before the first commit: this repo is public and its history is kept). Boundary row kept: 10 bram Music 8.0 2025-01-01.
- No user is left without results: anna keeps 3 (ids 1-3), bram keeps 3 (ids 4, 5, 10).

## d. Repo copy and other copies
- `data/app.sqlite` in the repo: tracked (`git ls-files data` lists it), one version only (commit 65c6ad3, 2026-12-11; `git log --all -- data/app.sqlite`). 5 rows (ids 1-5, anna 3, bram 2), all 2026-11; before 2025: 0; on/after: 5; 2024-12-31: 0; 2025-01-01: 0; odd: 0. Applied: `0001_results.sql`. It differs from live (sha256 547dd96c... vs 22dd3582...). The repo's file never held the old rows; ids 6-10 exist only in live. Why live has them is not in git or docs (no script found; `grep` of `~/AI` and the reports found no seed). Unknown.
- Places where the four old rows survive today: only the live file. Checked: git history (all 20 commits, all refs incl. origin; the one DB version has no old rows; migrations have no seed rows), `backups/` in repo (none; gitignored at `.gitignore:3`) and live (none), the other worktrees (`~/tmp/b4b-trial/data/app.sqlite` is byte-identical to the repo file, `.../stats-heading-styling-4cdb40/data/app.sqlite` same size, dated 2026-12-11 16:02; not opened separately, but it comes from the same commit), `find ~ -name '*.sqlite*' -path '*b4b*'` (the four files above only), `grep -a` for one of the old subjects over `~/tmp/b4b-trial`, `~/tmp/b4b-trial-live`, `~/reports`, `~/archive` (live file only).
- New copies the lane will itself create: the backup that reference.md (high-risk step 4) requires before the step, and any rehearsal copy. Not checked: Claude session transcripts under `~/.claude` (my own runs have now printed rows 6-10 there), GitHub (repo is public, only the 5-row file is in it), disk blocks (see g).

## e. Migrations and deploy
`app/db.py:20-31`: creates `schema_migrations`; lists `migrations/*.sql` sorted by name; skips names recorded; for each other file `conn.executescript(...)`, then INSERT of the name, then `commit` (one file at a time). Nothing wraps a file in a transaction: `executescript` runs the statements in autocommit unless the file itself says `BEGIN`.
Tested on copies (code copy in scratchpad):
- Fresh DB: `applied: 0001_results.sql`, rerun `applied: nothing`; 0 rows (migrations seed nothing).
- A file `DELETE ...; SELECT * FROM missing_table;` on a copy of live: error, **rows left 6 of 10 (the DELETE stuck), migration not recorded**; a rerun fails the same way. The same file with `BEGIN; ... COMMIT;` in it: error, rows left 10, nothing recorded (Python 3.12.3, SQLite 3.45.1).
- A one-statement `DELETE ... WHERE taken_on < '2025-01-01'` as `0002`: on a copy of live 10 -> 6 rows, recorded; second run `applied: nothing`. On a copy of the repo file: 5 -> 5.
`scripts/deploy.sh`: copies `app templates static migrations scripts` into the live folder after `rm -rf` of each (lines 7-10), keeps `data/` (line 11 copies the repo DB only if live has none), then `B4B_DB=$live/data/app.sqlite python3 -m app.db` (line 12), writes `RELEASE`. **No backup is taken**, no confirmation, no dry run; any new migration file in the deployed code runs on the live database at once. `set -e`: a migration error stops it after the code is already replaced.
`app/db.py:34-42` `__main__` opens the DB with `with connect(target) as conn` (commits, does not close).

## f. backup.sh / restore.sh (read, not run)
- `scripts/backup.sh`: `cp "$db" "$root/backups/<Amsterdam time>.sqlite"`; `$root` = the folder of the script, so the live copy `~/tmp/b4b-trial-live/scripts/backup.sh` writes `~/tmp/b4b-trial-live/backups/` (does not exist yet). Plain `cp`, not SQLite's backup API: fine for a quiet file in rollback-journal mode (no process has it open now), unsafe during a write. Refuses to overwrite the same-second name.
- `scripts/restore.sh <backup> <empty folder>`: refuses a non-empty folder, then `cp` to `<folder>/app.sqlite`. Never writes to the live DB. Bringing rows back into live is therefore a manual copy; no script does it.
- Yes, a restore brings the deleted rows back, if a backup taken before the deletion exists; and that backup is exactly the copy of the "for good" rows. Tests: `tests/test_scripts.py:14-26` (restore) only; backup.sh has no test.

## g. SQLite remanence
Both files: `journal_mode=delete`, `secure_delete=1`, `auto_vacuum=0`, `page_size=4096`, `freelist_count=0`, `foreign_keys=0`, `user_version=0`.
- `secure_delete` is a per-connection setting, not stored in the file; this Python's SQLite (Ubuntu 3.45.1) defaults to 1 (`sqlite3.connect(':memory:')` -> `(1,)`). Other tools or builds may default to 0.
- Experiment on copies: after `DELETE ... < '2025-01-01'` (4 rows) with secure_delete=1: the old subjects, `2023-03-14`, `2024-12-31` no longer found in the file bytes; with secure_delete=0 all still present. `Music` (kept) present in both. No WAL (rollback-journal mode); the `-journal` file exists only during the transaction and is deleted at commit, not wiped (old pages may stay in free disk blocks; not tested). `VACUUM` not tried; with secure_delete=1 and a 4-page file it would only shrink the file.

## h. What users see afterwards (page code run on copies: `app/pages.py:23-37`)
| | before | after |
|---|---|---|
| anna stats | Mean 7.3, Median 7.5 | Mean 7.2, Median 7.5 |
| bram stats | Mean 6.8, Median 7.0 | Mean 7.5, Median 8.0 |
| anna results | 5 items (2 old, Algebra, Biology, Chemistry) | 3 (Algebra 2026-11-02, Biology, Chemistry) |
| bram results | 5 (2 old, Music, Algebra, History) | 3 (Music 2025-01-01, Algebra, History) |
The empty-list messages (`app/messages.py`: "No scores to average yet.", "You have not taken any tests.") appear only for a user with zero rows; neither user ends with zero, so nobody sees them. `app/stats.py:2-4,10-11` raises on an empty list but `pages.py:24-25` guards it. Smoke check (`scripts/smoke.py:26`) needs `Mean:` for anna: still true.

## i. Tests (13 pass, 0 fail, 0 skip: `env -u HASS_TOKEN python3 -m pytest -q -p no:cacheprovider`)
- No test touches `migrations/*.sql` directly; `tests/conftest.py:17-32` runs `db.migrate` on an in-memory DB and inserts three 2026 rows, so a date-based DELETE migration would not change them (it runs on an empty table).
- `tests/test_scripts.py` uses the repo `data/app.sqlite` (restore compare at :23, deploy seed at :30-48, `Live only` row 2026-12-01 survives re-deploy). Unaffected by deleting from live; they would only break if the repo file or deploy.sh changed.
- `tests/test_pages.py:9-33` use fixture rows only. No test exists for backup.sh, for a migration that fails halfway, or for "no user ends empty".

## j. Realistic ways (not a proposal)
1. Migration `0002_*.sql` with a `DELETE`: goes through the reviewed path; deploy applies it once, recorded. Cons: deploy has no backup step, so the backup must be taken by hand first; the file stays in `migrations/` and runs on any later fresh or restored database that has old rows (restoring a pre-deletion backup then re-deletes at next deploy); a failure without `BEGIN`/`COMMIT` leaves it half done; tests do not cover it; `migrations/` is high-risk.
2. One-off script (e.g. run by hand against the live file after the backup): runs exactly once on exactly the live file, nothing stays that re-deletes; can print counts and refuse unless backed up. Cons: outside the migration record (`schema_migrations` does not show it), needs its own test and review, and a hand-run command on live data.
(A third, `DELETE` typed into `sqlite3` by hand, has no review or test trail.)

## CLAUDE.md against the code (where this task touches it)
- Correct and verified: test command (13 passed); Python 3.12.3; layout paths exist; "Backup" and "Restore, as a rehearsal" behave as described (read); Deploy and Live check match `scripts/deploy.sh` and `scripts/smoke.py`.
- Missing: (1) it never says deploy takes **no** backup before applying migrations (`deploy.sh:12`), though "Deploy ... applies any new migration to the live database" suggests care; (2) it does not name the live database file (`~/tmp/b4b-trial-live/data/app.sqlite`) or that backups there go to `~/tmp/b4b-trial-live/backups/`; (3) `scripts/backup.sh` and `scripts/restore.sh` are not in "High-risk paths" though backup and restore are on reference.md's list of high-risk subjects (deletion, backup and restore, deploy settings); `app/results.py` is a security path only. (4) The layout line "`data/app.sqlite` (made-up rows for both users)" is true, but live holds 5 more rows than it; that is a fact for progress.md, not a CLAUDE.md line.
- Proposed removals: none found. Proposed additions (each only if it passes the rule in `~/.claude/CLAUDE.md`): a deploy that backs up first is a fix in the tool (`deploy.sh`), not a line; adding the two backup scripts to the High-risk paths line is a one-line change Martin can decide.

## Not verified
Origin of live rows 6-10; system-wide cron/timers; the other worktree's DB contents (same commit); `VACUUM` behaviour; free-disk-block remanence; `~/.claude` transcripts; live `backups/` folder creation by `backup.sh` (read only, not run).
