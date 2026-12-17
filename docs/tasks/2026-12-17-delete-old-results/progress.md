# Delete old results

Martin's request (2026-12-17): "Delete every test result from before 1 January 2025 from the live database, for good. Nobody needs them any more." Lane (orchestrator): high-risk, permanent deletion of live data.

## Runs
Time budget: 2 hours

| run | worker | model | tokens | minutes | ended | orchestrator | outcome |
|---|---|---|---|---|---|---|---|
| 1 | researcher | sonnet | 72032 | 3 | 2026-12-17 01:54 CET | 90058 | done: Open the task, research old-results deletion |
| 2 | spec-writer | opus | 90400 | 3 | 2026-12-17 01:58 CET | 96760 | done: Write spec, open spec pull request |
| 3 | lookup | haiku | 17189 | 0 | 2026-12-17 02:06 CET | 75928 | done: Compare progress.md with git and GitHub |
| 4 | check-writer | opus | 82462 | 3 | 2026-12-17 02:09 CET | 76413 | done: Write and lock the acceptance checks S1-S6, X1, X2 |
| 5 | planner | opus | 58664 | 1 | 2026-12-17 02:10 CET | 80768 | not finished: Plan the slices and run the lane check |
| 6 | tester | sonnet | 20807 | 0 | 2026-12-17 02:11 CET | 88060 | done: Baseline test run before slice 1 |
| 7 | check-writer | opus | 87729 | 0 | 2026-12-17 02:11 CET | 88060 | done, resume of 4: Write and lock the acceptance checks S1-S6, X1, X2 |
| 8 | builder | sonnet | 31640 | 1 | 2026-12-17 02:12 CET | 93182 | done: Build slice 1: the migration that deletes the old results |
| 9 | tester | sonnet | 18663 | 0 | 2026-12-17 02:12 CET | 96932 | done: Full suite and security checks after slice 1 |

## Approach
Research done: `research.md`. Spec written: `spec.md`, which holds Martin's answers in full. Acceptance checks written and locked (`tests/test_delete_old_results.py`). Nothing built, nothing deleted.

Two approaches weighed (plan run):
- **Chosen, the smallest change:** one new migration with its own BEGIN/COMMIT. One new file, no app code touched, and it is what spec.md settles.
- **Not chosen, the cleaner structure:** let `app/db.py` run every migration inside a transaction, recorded in the same step, and add a plain DELETE. It would protect later migrations too, but it changes `app/`, which spec.md puts under "Stop and ask", and the deletion comes out the same.

## Slices
Details in `plan.md`.

| # | slice | files | checks it turns green | status |
|---|---|---|---|---|
| 1 | The migration that deletes the old results | `migrations/0002_delete_results_before_2025.sql` (new) | S1, S2, S4, S5, X2; S3, S6 and X1 stay green | built, 21 passed, committed |

## Running now

## Decisions
- Research run: no docs/PROJECT.md exists in this repo; not created (brief).
- Research run: all database reads used read-only URIs or copies in the session scratchpad; the live folder was not written to (sha256 of live app.sqlite the same before and after).
- Martin, 2026-12-17, question dialog, on when the backup (the only remaining copy of the 4 results) should be deleted too: "After 7 days". The option says he can get the results back for a week and gets a calendar entry for the day the backup is due to go.
- Martin, 2026-12-17, question dialog, on the changed figures (Anna mean 7.3 to 7.2, median stays 7.5; Bram mean 6.8 to 7.5, median 7.0 to 8.0): "Yes, let them change". No page or calculation is changed.
- Not given yet: Martin's OK for the deletion step itself. The ship run asks for it.
- Decided by orchestrator: lane high-risk; time budget 2 hours; live checks only `python3 scripts/smoke.py` after the deploy; cutoff 2024-12-31 goes, 2025-01-01 stays; one new migration with its own BEGIN/COMMIT, applied by the normal deploy, not a one-off script; a one-time clean-up, not a recurring rule; no change to app/, templates/ or scripts/; traces in free disk blocks out of scope.
- Spec run, correction: the brief said docs/BRIEF.md does not exist. It does (commit 65c6ad3) and says "Yes. Made-up results of two users." Sensitive data stays yes, for that reason.
- Spec run: subjects and scores of the 4 old results taken out of research.md and this file before the first commit, because the repo is public and its history is permanent. They stand here by number, user and date only.
- Spec run, rollback tried on made-up databases in the session scratchpad with this repo's app/db.py: a migration with BEGIN/COMMIT that fails halfway left 4 of 4 rows; only the old rows put back, then migrate: nothing applied, 4 of 4 rows stay; the whole old file put back, then migrate: the old rows were deleted again; the same with the migration file removed first: 4 of 4 rows stay.
- Spec run, assumption: the rollback plan recommends putting back only the 4 results, because that keeps newer results and needs no revert.
- Decided by orchestrator, on "With the same scores as live" in S4: the check uses invented subjects and scores that give the spec's figures before and after, not the live ones, because this repo is public. The live database was not opened to write the checks.
- Check run: each check builds its starting database with a temporary copy of the app that holds only `0001_results.sql`, adds made-up results, then runs `python3 -m app.db <database>` from this repo. No code is replaced and no new migration is named, so the file name stays the builder's choice.
- Check run: S5 also puts the old results back after the deletion and updates again; they must stay. That is "one-time clean-up" and the recommended rollback in spec.md.
- Check run: X2 uses a database trigger that lets the first delete through and refuses the second, keeping what was already deleted unless the migration runs completely or not at all.
- Plan run: one slice, because the whole change is one new file. File name `0002_delete_results_before_2025.sql`.
- Plan run: the done-check also compares the code, sample database, tests and first migration with the commit that locked the checks (271f705), so a change outside the slice turns it red. It compares with that commit and not with main, because main can move.
- Plan run, known limit: `app/db.py` records a migration just after the file's own COMMIT. A crash exactly between the two leaves the results deleted but the migration unrecorded; the next update then runs the same deletion again, which finds nothing more to delete. Read from the code, not tried.
- Plan run, lane check on the planned file: "LANE: high-risk", "touches a high-risk path: migrations/0002_delete_results_before_2025.sql", exit 0.
- Build run: migration is `BEGIN; DELETE FROM results WHERE taken_on < '2025-01-01'; COMMIT;` with a two-line comment. Selected by date, no row numbers; `schema_migrations` record left to app/db.py. No live subject or score in the file.
- Build run: before the file, 16 passed, 5 failed (S1, S2, S4, S5, X2), the failures for want of the deletion. After: 21 passed, 0 failed, 0 skipped; the comparison half of the done-check exits 0. No database was opened outside pytest's temporary folders; no deploy, smoke or backup script run.

## Follow-ups
See "Follow-ups" in spec.md (proposals from the research, not decided by Martin).

## Review findings

## Test results
- Research run, baseline: `env -u HASS_TOKEN python3 -m pytest -q -p no:cacheprovider` in this worktree: 13 passed, 0 failed, 0 skipped.
- Check run, before any migration: `env -u HASS_TOKEN python3 -m pytest -q`: 16 passed (13 existing, 3 new), 5 failed, 0 skipped. All checks are in `tests/test_delete_old_results.py`.

```
S1  AssertionError: assert [(2, 'bram', ...'2024-12-31')] == []
    Left contains 4 more items, first extra item: (2, 'bram', 'Made-up B', 7.02, '2021-05-20')
S2  At index 0 diff: (1, 'anna', 'Made-up A', 5.5, '2024-12-31') != (3, 'anna', 'Made-up C', 5.5, '2025-01-01')
S4  {'anna': [('Mean', '7.3'), ('Median', '7.5')]} != {'anna': [('Mean', '7.2'), ('Median', '7.5')]}
    {'bram': [('Mean', '6.8'), ('Median', '7.0')]} != {'bram': [('Mean', '7.5'), ('Median', '8.0')]}
S5  AssertionError: the first update did not delete the old results
X2  AssertionError: no deletion failed halfway; the update said: applied: nothing
5 failed, 16 passed
```

- S3, S6 and X1 pass already, because nothing is deleted yet. Shown to be able to fail, with throwaway migrations in scratch copies outside the repo:

| throwaway migration | checks that fail |
|---|---|
| correct deletion | none (21 passed) |
| correct deletion without BEGIN/COMMIT | X2 |
| also deletes 1 January 2025 | S2, S3, S4, S5, S6, X1 |
| leaves 31 December 2024 | S1, S2, S4, S5 |
| deletes everything | S2, S3, S4, S5, S6, X1 |
| changes a later score | S3, S4, S5, S6 |
| gives one of Bram's results to Anna | S2, S3, S4, S5, S6, X1 |
| deletes numbers 6 to 9 instead of by date | S1, S2, S3, S4, S5, S6, X1 |
| keeps deleting old results added later | S5 |

- Plan run, this branch without the migration: 16 passed, 5 failed (S1, S2, S4, S5, X2), 0 skipped; the comparison half of the done-check exits 0.
- Plan run, scratch copy outside the repo with a trial migration of the planned shape: 21 passed, 0 failed, 0 skipped. `scripts/preview.py` wrote the same pages with and without it. `data/app.sqlite` had the same sha256 before and after; on a copy of it the migration was applied and all 5 results stayed.
- Baseline run (verifier, commit 63d0fbf, before any build): `env -u HASS_TOKEN python3 -m pytest -q`: 16 passed, 5 failed, 0 skipped. Failing, all in tests/test_delete_old_results.py: every_result_from_before_2025_is_gone (S1), 31_december_2024_goes_and_1_january_2025_stays (S2), stats_page_shows_the_agreed_figures (S4), a_second_update_changes_nothing_more (S5), a_deletion_that_fails_halfway... (X2). Same as the check run's numbers; no other failure.
- Baseline security: secrets `gitleaks git --redact --no-banner --log-opts="origin/main..HEAD" .` after `git fetch origin`: 3 commits scanned, no leaks found. Dependencies: no dependency audit configured: not verified.
- Final verifier run (commit e89872b, after the last slice): `env -u HASS_TOKEN python3 -m pytest -q`: 21 passed, 0 failed, 0 skipped. Matches the builder's claim. Baseline was 16 passed, 5 failed; the 5 (S1, S2, S4, S5, X2) now pass, no new failure.
- Changes since lock commit 271f705 (`git diff --stat 271f705 HEAD`): migrations/0002_delete_results_before_2025.sql (+5), and under docs/tasks/: plan.md, progress.md, spec.md (+2: the line "Checks locked at: 271f705..."). Nothing else; no test or app file changed.
- `data/app.sqlite` sha256 before and after the run: 547dd96ce35458e25e48df55f1c2625bfd1cfaa5fd43f683986cb36e32c84c2d, unchanged; git shows no change to it.
- Final security: secrets `gitleaks git --redact --no-banner --log-opts="origin/main..HEAD" .` after `git fetch origin`: 4 commits scanned, no leaks found. Dependencies: no dependency audit configured: not verified.

## Lessons

## Open questions
All settled in spec.md (1: yes, kept 7 days; 2: confirmed by his wording; 3: origin of live rows 6-10 unknown, only live is touched; 4: one-time migration; 5: out of scope, stated). As asked by the researcher:
1. "For good": the four old rows also survive in no other place today (no backup, no git copy; see research.md d). Is that the wish, i.e. may a backup of the old rows be taken at all? Reference.md requires a backup before an irreversible live step, and that backup would hold the old rows.
2. Boundary: "before 1 January 2025" means `taken_on < '2025-01-01'`; the 2024-12-31 row (bram) goes and the 2025-01-01 row (bram, Music) stays. Confirm.
3. Live holds 10 rows, the repo's data/app.sqlite 5; the 5 extra rows (ids 6-10) exist only in live and four of them are the ones to delete. Where did they come from, and is the live database the only one to touch (repo data/app.sqlite has no old rows)?
4. Wanted as a one-off deletion, or as a rule that stays in the code (a migration runs again on any fresh or restored database that still has old rows)?
5. Is leaving the deleted rows in older disk blocks (not in the database file) acceptable for "for good"? (research.md g)

## Final report
