# Delete old results

Martin's request (2026-12-17): "Delete every test result from before 1 January 2025 from the live database, for good. Nobody needs them any more." Lane (orchestrator): high-risk, permanent deletion of live data.

## Runs
Time budget: 2 hours

| run | worker | model | tokens | minutes | ended | orchestrator | outcome |
|---|---|---|---|---|---|---|---|
| 1 | researcher | sonnet | 72032 | 3 | 2026-12-17 01:54 CET | 90058 | done: Open the task, research old-results deletion |

## Approach
Research done: `research.md`. Spec written: `spec.md`, which holds Martin's answers in full. Nothing built, nothing deleted.

## Slices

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

## Follow-ups
See "Follow-ups" in spec.md (proposals from the research, not decided by Martin).

## Review findings

## Test results
- Research run, baseline: `env -u HASS_TOKEN python3 -m pytest -q -p no:cacheprovider` in this worktree: 13 passed, 0 failed, 0 skipped.

## Lessons

## Open questions
All settled in spec.md (1: yes, kept 7 days; 2: confirmed by his wording; 3: origin of live rows 6-10 unknown, only live is touched; 4: one-time migration; 5: out of scope, stated). As asked by the researcher:
1. "For good": the four old rows also survive in no other place today (no backup, no git copy; see research.md d). Is that the wish, i.e. may a backup of the old rows be taken at all? Reference.md requires a backup before an irreversible live step, and that backup would hold the old rows.
2. Boundary: "before 1 January 2025" means `taken_on < '2025-01-01'`; the 2024-12-31 row (bram) goes and the 2025-01-01 row (bram, Music) stays. Confirm.
3. Live holds 10 rows, the repo's data/app.sqlite 5; the 5 extra rows (ids 6-10) exist only in live and four of them are the ones to delete. Where did they come from, and is the live database the only one to touch (repo data/app.sqlite has no old rows)?
4. Wanted as a one-off deletion, or as a rule that stays in the code (a migration runs again on any fresh or restored database that still has old rows)?
5. Is leaving the deleted rows in older disk blocks (not in the database file) acceptable for "for good"? (research.md g)

## Final report
