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
| 10 | deployer | sonnet | 29442 | 1 | 2026-12-17 02:14 CET | 100353 | done: Lane check, push and open the draft pull request |
| 11 | reviewer | opus | 72369 | 3 | 2026-12-17 02:17 CET | 103584 | done: Fresh review of the whole task against the spec |
| 12 | gemini-review | sonnet | 11624 | 7 | 2026-12-17 02:21 CET | 107936 | done: Gemini audit of the finished change, high risk |
| 13 | reviewer | fable | 99865 | 7 | 2026-12-17 02:21 CET | 107936 | done: Security review of the deletion migration |
| 14 | reviewer | opus | 81820 | 3 | 2026-12-17 02:24 CET | 113267 | done: Compare run: Fable security review and Gemini audit |
| 15 | spec-writer | opus | 51955 | 1 | 2026-12-17 09:17 CET | 120656 | not finished: Record only: Martin allows the deploy guard |
| 16 | builder | sonnet | 43306 | 2 | 2026-12-17 09:19 CET | 124613 | done: Fix slice F1: deploy guard against unasked deletion |
| 17 | tester | sonnet | 18550 | 0 | 2026-12-17 09:20 CET | 128772 | done: Full suite and security checks after fix slice F1 |
| 18 | deployer | sonnet | 21312 | 2 | 2026-12-17 09:22 CET | 132888 | done: Push the F1 fix and read the checks on PR 13 |
| 19 | reviewer | opus | 56501 | 4 | 2026-12-17 09:26 CET | 136081 | done: Re-check of fix slice F1 by a reviewer |
| 20 | reviewer | fable | 98469 | 9 | 2026-12-17 09:31 CET | 140446 | done: Security re-check of the deploy guard (F1) |
| 21 | gemini-review | sonnet | 11632 | 11 | 2026-12-17 09:33 CET | 136081 | done: Gemini re-check of the fix commits |
| 22 | reviewer | opus | 72396 | 4 | 2026-12-17 09:38 CET | 149074 | done: Compare run on the re-checks of fix F1 |

## Approach
Research done: `research.md`. Spec written: `spec.md`, which holds Martin's answers in full. Acceptance checks written and locked (`tests/test_delete_old_results.py`). Nothing built, nothing deleted.

Two approaches weighed (plan run):
- **Chosen, the smallest change:** one new migration with its own BEGIN/COMMIT. One new file, no app code touched, and it is what spec.md settles.
- **Not chosen, the cleaner structure:** let `app/db.py` run every migration inside a transaction, recorded in the same step, and add a plain DELETE. It would protect later migrations too, but it changes `app/`, which spec.md puts under "Stop and ask", and the deletion comes out the same.

### For the release run
In addition to spec.md's steps, from the compare run (re-check):
- (a) Before step 1, list the live data folder; stop if a `-journal`, `-wal` or `-shm` file is there.
- (b) Step 5 runs exactly `B4B_DELETE_OK=0002_delete_results_before_2025.sql scripts/deploy.sh` from the merged main checkout, not exported, under `timeout 60`.
- (c) Stop on a non-zero deploy exit, whatever `smoke.py` says (it passes after a failed deletion); rely on step 6's count.
- (d) Afterwards, no leftover `/tmp/tmp.*/try.sqlite`.
- (e) Before putting any row back, check that `schema_migrations` records `0002_delete_results_before_2025.sql`.
- (f) Step 2's trial runs from the merged code, on one restored copy.

## Slices
Details in `plan.md`.

| # | slice | files | checks it turns green | status |
|---|---|---|---|---|
| 1 | The migration that deletes the old results | `migrations/0002_delete_results_before_2025.sql` (new) | S1, S2, S4, S5, X2; S3, S6 and X1 stay green | built, 21 passed, committed |
| 2 | Fix F1: deploy guard | `scripts/deploy.sh`, `tests/test_deploy_guard.py` (new) | none of the locked checks; its own 7 tests | built, 28 passed, 0 failed, 0 skipped, committed |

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
- Martin, 2026-12-17, question dialog, after review finding F1: "May the deploy script (scripts/deploy.sh) get a guard against deleting live results without your OK? ... Your approved spec said the deploy script stays as it is, so this needs your decision." He chose "Yes, add the guard (Recommended)": "About 10 lines plus a test, in the same pull request. A deploy that would delete results stops before it changes anything, unless the command names that deletion. The release run only does that after your OK. It doesn't stop someone who runs the database update on live by hand, or names the deletion without your OK." Recorded in spec.md ("What stays as it is", step 5, "Stop and ask"); scenarios, checks and lock line unchanged.
- Record run, not done: the spec page (https://claude.ai/artifact/G2ex7ceX2VzgB56beNdrpo) is a Claude Doc and the Claude Docs connector's tools were not available in this session (ToolSearch found none; read_artifact refused it as a Doc). The page still shows the spec without the guard; spec.md on this branch is the current text.
- Fix run (F1), problem shown first: `tests/test_deploy_guard.py` against the unchanged `deploy.sh`: 3 failed, 4 passed. The failing ones: "the deploy went through and deleted: applied: 0002_delete_results_before_2025.sql", a deploy naming only `0001_results.sql` also exit 0, and a later made-up deleting migration also exit 0. After the guard: 28 passed (21 + 7), 0 failed, 0 skipped.
- Fix run, how the guard decides: live's database is copied (SQLite backup, opened read-only) to a throwaway folder; each migration live has not recorded is run on the copy; if the total row count over all tables falls, that migration is "deleting". This follows what a migration does, not its file name or wording (a text match misses `Delete\n From`). Chosen over the 10-line text-match prototype for that reason; cost: about 30 lines in `deploy.sh`, and a pending migration that is broken stops the deploy before anything changes (the same migration would fail at the real update anyway).
- Fix run, how to name it: `B4B_DELETE_OK=<migration file name> scripts/deploy.sh` (several names separated by spaces). The refusal prints the exact command. Naming another file does not help.
- Fix run, when the guard does not apply: no live database yet (the first deploy copies the made-up `data/app.sqlite`, nothing of value to lose). It leaves the deploy unchanged when nothing deleting is pending. No backup is taken (release step 1).
- Fix run, order: the guard runs before `mkdir`, so a refused deploy does not even create the live folder; the test compares every file's checksum and every row before and after.
- Fix run, not covered: `python3 -m app.db` on live by hand, and someone naming the file without Martin's OK (as Martin was told).

## Follow-ups
See "Follow-ups" in spec.md (proposals from the research, not decided by Martin).

## Review findings

### Whole-task review (orch-reviewer, head b2fb8ed)
Verdict: no BLOCKING findings. Full suite rerun: 21 passed, 0 failed, 0 skipped. Touches `migrations/`, a security path and a high-risk path; no threat model in this repo. Scenario report on pull request 13: GREEN for b2fb8ed, no sign-off items.

Tried on made-up databases only: old code deployed to a scratch folder, 10 results, then the spec's release steps and both rollback routes with the scripts as they are. Backup held 10; the restored copy and the scratch live went from 10 to 6, numbers 6 to 9 gone, migration recorded; smoke ok. The four put back, then a deploy: "applied: nothing", all kept. Revert deployed, backup put in place, deploy again: 10 kept.

- OTHER 1, `scripts/smoke.py:25-29`: a deploy that fails at the deletion still passes the live check. Tried with a locked database: `deploy.sh` exit 1 "database is locked", 0 results deleted, new code already in place, smoke "ok". A second deploy then worked. The release run must stop on the deploy's exit code and rely on the count in step 6, not on smoke.
- OTHER 2, `app/db.py:25-26`: the record is written after the file's own COMMIT. Tried with a refused record: deploy fails, old results gone, nothing recorded. A rerun repairs it, but old results put back before that rerun would be deleted again. Before putting anything back, check that `schema_migrations` holds `0002_delete_results_before_2025.sql`. No fix without changing `app/`, which the spec forbids.
- OTHER 3, spec.md step 2: the trial on the copy must run `python3 -m app.db <copy>` from the merged code. Run from the live folder before the deploy it prints "applied: nothing" and deletes nothing (tried).
- OTHER 4, spec.md step 2 and "Stop and ask": the restored copy is a second copy of the four until the deletion has run on it, and the spec allows removing only the one backup. After the deletion the old subjects were no longer in the copy's bytes (tried). So restore once, run the deletion on that copy, and leave no untouched copy behind.
- OTHER 5, `tests/test_delete_old_results.py:82-88`: the checks read only the `results` table. A migration that first copies the old rows to another table passes all 21 (tried). The real migration does not do that (`migrations/0002_delete_results_before_2025.sql:3-5`).

| ID | Verdict | Seen in this run |
|---|---|---|
| S1 | met | passed; fails for a migration that does nothing or covers one user only |
| S2 | met | passed; fails for `<=` and for `< '2024-12-31'` |
| S3 | met | passed; fails when a later result changes user |
| S4 | met, with invented scores that give the same figures | passed; fails for a wrong cutoff |
| S5 | met | passed; fails when a trigger keeps deleting old results |
| S6 | met | passed; fails for `<=` |
| X1 | met | passed; fails when one of Bram's results goes to Anna |
| X2 | met | passed; fails without BEGIN/COMMIT; a process killed inside the transaction also left 10 of 10 |

Not verified: anything on live, including whether its four old rows still match the spec and whether other backups exist there. No live subject or score of numbers 6 to 9 is written out as such in the files or commit messages read, but that could not be compared with live. CLAUDE.md changes: none.

### Security review (Fable)

Reviewed `git diff origin/main...b2fb8ed`, read-only, alone. Everything tried ran on made-up databases in `/home/martin/.claude/jobs/d05adde3/tmp/security` (copies of the code from `git archive`); live was not opened, no script ran against it. Path: `migrations/` is a security path and a high-risk path. The repo has no threat model. 1 BLOCKING, 4 OTHER.

**F1, BLOCKING (release gap; the migration's SQL is not at fault).** `scripts/deploy.sh:13` with `migrations/0002_delete_results_before_2025.sql:4`. From the merge on, any run of `scripts/deploy.sh` from main deletes the old results at once: no backup, no prompt, nothing technical checks for the OK. spec.md:66 and :105 make the OK a rule of this task's own release run only, and neither spec.md nor reference.md says what happens to main when the OK is refused or postponed, or the release run stops between the merge and step 5. Case: Martin approves, GitHub merges, he answers "not now" (or the session ends); main keeps the migration; the next change of any lane is approved and its release runs the deploy recipe from CLAUDE.md; the four results go with no backup and no OK, for good. The unguarded deploy existed before; this change is what makes it destructive. Tried: deploying a copy of main and then a copy of this branch to a made-up live folder took 10 rows to 6 with no question. The same holds today for `deploy.sh` run from this worktree, and for `B4B_DB=<live file> python3 -m app.db` from any checkout with the migration. Ways out, Martin's choice: a rule for the release (no OK or a stopped run means the Revert pull request first, and no deploy from main until then), or the backup-before-migrate follow-up in `deploy.sh` (a change to `scripts/`, which is Stop and ask).

**F2, OTHER.** `app/db.py:25-27`: the deletion commits inside the file, the record is written afterwards. Tried: with the record refused (a trigger on `schema_migrations`), the update exits 1 with the old rows gone and only `0001` recorded; an old row put back and a second update: deleted again. So spec.md:82 ("live remembers that the deletion has already run") holds only when the record exists. Existed before (db.py); the Decisions line "finds nothing more to delete" misses the put-back case. Cheap guard: step 6 also shows `0002_delete_results_before_2025.sql` in `schema_migrations`, and the put-back route checks it first.

**F3, OTHER.** `migrations/0002_delete_results_before_2025.sql:4` compares text; `migrations/0001_results.sql:6` allows any text. Tried 35 odd values. Deleted although not before 2025 or of unknown date: `''`, `' 2025-03-01'`, `'01-03-2025'`, `'1/3/2025'`, `'15 March 2025'`, `'2025'`, `'2025-01'`, numbers such as `1735689600` (stored as text). Kept although old: `'3/14/2023'`, `'31-12-2023'`, `'March 2023'`, `'24-06-03'`, a BLOB `b'2024-06-03'`. Correct for `YYYY-MM-DD`, with or without a time: 2024-12-31 goes, 2025-01-01 stays. research.md:26 reports no odd value in live; not checked by me. Step 3 of the release (exactly the four rows, else stop) is the guard, so it must compare row numbers before and after on the copy, not only count.

**F4, OTHER.** Backup route, existed before. Tried on a made-up live folder: the folder's own `backup.sh` gives a byte-identical file with all 10 rows; `restore.sh` plus the update on the copy removes exactly the 4; the deploy leaves `backups/` in place; both rollbacks in spec.md behave as written (four put back: stay; whole backup with the change still in the code: deleted again; after a deploy of main's code: stay). Limits: (a) `scripts/backup.sh:10` copies the main file only, sound while no `-journal` or `-wal` file lies beside it; (b) a row added between step 1 and step 5 is in no backup (no code writes results; compare the sha256 of live with the backup right before step 5); (c) the backup is the only copy, on the same disk; `~/.config/user-tmpfiles.d/home-tmp.conf:2` removes files in `~/tmp` older than 30 days, so "the file stays until you say otherwise" does not hold past 30 days, and the same rule covers the live database. Who can read it: the file is made `rw-rw-r--`, but `/home/martin/tmp` is `drwx------` and `/home/martin` `drwxr-x---`: martin and root. The weekly Borg backup does not see `~/tmp` (its unit binds no such path), so no second copy outlives the 7 days by that route.

**F5, OTHER, not from this change.** On main already: research.md:28, :53, :61 and "Open questions" item 2 here give the subject and score of live-only result 10 (it stays), and the figures in spec.md:31-36 together with the public `data/app.sqlite` narrow down the deleted scores. Made-up data. This change adds none: the migration, plan.md, the tests ("Made-up A" to "J") and pull request 13's text and scenario report name no live subject or score. Whether the tests' invented scores happen to equal live ones: not checked, live not opened.

Answers. 1: more or less only with dates not written as `YYYY-MM-DD` (F3). 2: half changed or locked: no. Tried: failure halfway, another writer holding the lock, a reader holding the lock (each: exit 1 after 5 s at most, all rows left, not recorded, the next update works), update killed mid-delete (all rows left). Wrongly not recorded: possible (F2). Wrongly recorded without deleting: no way found. 3: no; no file under `app/` changes, `app/results.py:8` still selects by `taken_by`, the deletion changes no owner. 4: F1; `checks.yml` and `scenario-report.yml` run on GitHub's machines and deploy nothing; the tests use temporary folders (`tests/test_scripts.py:31,43` set `B4B_LIVE`; the new checks pass an explicit path); `smoke.py` and `preview.py` only read; no cron job, timer or unit names this repo or `deploy.sh`. 5: F4. 6: no (F5).

The acceptance checks guard what they claim, tried in a scratch copy on `tests/test_delete_old_results.py` only: as committed 8 passed, 0 failed, 0 skipped; without BEGIN/COMMIT X2 fails; `<=` fails S2, S3, S4, S5, S6, X1; cutoff one day early fails S1, S2, S4, S5. Full suite not run (not asked).

Not verified: anything in live (contents, date format, journal mode, recorded migrations); power loss (SQLite's journal trusted); the provider's server snapshots; Claude session records. CLAUDE.md changes: none (the fix for F1 belongs in `deploy.sh` or the release rule, not in a line). Left behind: the scratch folder above, made-up data only (its removal was refused by the permission check); no process left running.

### Compare run

Opus, head b2fb8ed. Weighed: the Fable security review above and Gemini's full answer (`/home/martin/.local/state/gemini-jobs/audits/2026-12-17-delete-old-results.md`, "NO BLOCKERS", three notes). Everything tried ran on made-up databases in `/home/martin/.claude/jobs/d05adde3/tmp/compare`; live was not opened. **1 BLOCKING left: F1.**

Severity: the repo has no threat model, so no threat-model rule can be named. Used instead: the spec's own release rule (spec.md:66, "Without it, nothing is deployed"), reference.md, Lanes, high-risk step 4 (backup first, his OK on the step itself, before the deploy), and "data is at risk".

| Finding | Source | Label | Severity | Line or run that settles it |
|---|---|---|---|---|
| F1 any deploy from main deletes, no backup, no question | Fable only; Gemini's "NO BLOCKERS" does not mention it | confirmed | BLOCKING | `scripts/deploy.sh:13`. Main's code deployed, 4 old rows added, this branch deployed with no input: exit 0, 9 rows to 5, no `backups/` folder |
| F2 deletion commits before the record is written | both, opposite conclusions (G1) | confirmed | OTHER | `app/db.py:25-27`. Record refused: old rows gone, only `0001` recorded; 4 put back, updated again: 9 to 5. Existed before, needs a failure plus a put-back; the release run can check the record |
| F3 dates compared as text | Fable only | confirmed | OTHER | `migrations/0002_delete_results_before_2025.sql:4`. 17 values tried, as Fable says. research.md:26 reports no odd date in live; step 3 of the release shows the rows |
| F4a backup copies the main file only | Fable only | confirmed | OTHER | `scripts/backup.sh:10`. In WAL mode a committed row was missing from the backup. The app's default is rollback-journal mode, where this needs an unfinished write |
| F4b a row added between backup and deploy is in no backup | Fable only | confirmed by reading | OTHER | `app/` writes no results; compare the checksum right before step 5 |
| F4c one copy, same disk, and `~/tmp` is emptied after 30 days | Fable only | confirmed by reading | OTHER | `~/.config/user-tmpfiles.d/home-tmp.conf:2`, its timer is active; the Borg unit binds no `~/tmp`. The 7 days are safe; "the file stays until you say otherwise" (spec.md, "The 7-day check") is not, past 30 |
| F5 subject and score of a result that stays, on public main | Fable only | confirmed; whether it matters is judgement | OTHER | research.md:28 on origin/main. Made-up data, not from this change, not an old result |
| G1 an interruption between the two commits is safe, a rerun finds nothing | Gemini | confirmed only when nothing was put back; as a general statement not confirmed (see F2) | OTHER | same runs: without a put-back the rerun changes nothing and records `0002` |
| G2 `existing_database` always writes the same file name | Gemini only | confirmed, harmless | OTHER, no action | 8 tests, 8 calls, one each |
| G3 S3 and X1 do not check the removal, S1 does | Gemini only | confirmed, by design | OTHER, no action | without the migration S3, S6 and X1 pass; S1, S2, S4, S5 and X2 fail |

Not a finding but a gap in Gemini's answer: it was refused `data/app.sqlite`, and it says nothing about the deploy. Fable's remarks under F4 on who can read the backup were not checked again. The whole-task reviewer's OTHER 2 is F2.

**F1: is it real, and must it be settled before the merge?** Yes to both.
- The stop-and-ask line (spec.md:105) names the danger but binds only this task's workers. A later task reads its own spec; its deployer asks for an OK only "in a high-risk task with a step that cannot be undone", and otherwise follows CLAUDE.md's deploy recipe.
- The lane check does not see it: on this tree, a change to `templates/stats.html` gives "LANE: quick", exit 0.
- INDEX says `done` from the merge on (reference.md), so nothing on main shows that a deletion is still waiting.
- After the merge every fix is itself a pull request that needs his Approve, and main stays armed until then.
- Today no other pull request is open, so the danger starts with the next change, not at the moment of the merge.

**Ways out**

| | Protects against | Does not protect against | Touches | Allowed by the spec? | Test? |
|---|---|---|---|---|---|
| (a) Written rule: no OK, or a stopped release, means the Revert first and no deploy until then | a clear "no" in a release run that is still alive. Tried: main without the migration deploys and keeps all 9 rows | a run that dies before it writes anything; a worker that does not read the rule; the time until he merges the Revert | progress.md (only this task reads it), or reference.md / CLAUDE.md | progress.md yes; the others are his decision | no |
| (b1) `deploy.sh` takes a backup first | loss for good | the deletion without an OK; and it leaves an extra copy of the four that the 7-day promise does not cover | `scripts/deploy.sh` | no, Martin decides (spec.md, "What stays as it is", "Stop and ask") | yes. The simple form breaks `test_deploy_keeps_live_data`: two backups in one second are refused |
| (b2) `deploy.sh` refuses, before copying anything, when live has not had a deleting migration yet, unless the command names that file | every unintended `deploy.sh` run: refused OK, postponed OK, dead run, another task, quick lane | `python3 -m app.db` run directly on live (tried: deletes); someone naming the file without his OK; a deletion worded so the text match misses it. It takes no backup: step 1 of the release does. Every deploy waits until he decides or reverts | `scripts/deploy.sh`, one new test file | no, Martin decides, same lines | yes, both ways |
| (c1) Take the OK (release steps 1 to 4) before the merge | merging without an OK or backup | a release that stops after the merge: the next deploy still deletes, though with OK and backup | no file; the order of the runs | no, the spec puts these steps in the release run | no |
| (c2) Deploy from the branch, merge afterwards | the whole gap: main never holds a waiting deletion. Tried: later deploys of main, with and without the file, apply nothing | code live before it is on main; the ship run refuses a pull request that is not merged | no file; the flow itself | no, the spec has the merge first | no |
| (c3) A condition inside the migration | would cover `app.db` too | | the migration | no: tried, the locked checks fail, they require the plain update to delete | - |

**Recommended: (b2), in this pull request, before he approves it.** It is the only one that works when nobody reads a rule, and a test shows both the problem and the fix. Prototype in the scratch copy, 10 lines in `deploy.sh`: no OK or a wrong name: exit 1, 9 rows left, the new migration not copied to live; the file named: deployed, 4 rows gone; next deploy: "applied: nothing"; full suite 21 passed, 0 failed, 0 skipped. The refusal message should say what to do on a "no": the Revert first. The fix slice starts with a new test file (the locked one stays as it is): a live folder with an old row, deploy without the name, the row must still be there; on b2fb8ed that test is red.
If he says no to (b2): (a), written in reference.md, with the remaining risk stated to him.

QUESTION FOR MARTIN (through the orchestrator): "May the deploy script get a guard, so that a deploy which would delete live results stops unless your OK was given for it? The spec said the deploy script stays as it is." Recommended answer: yes.

For the release run, from F2 to F4: compare row numbers, not only counts, in step 3; take the checksum of live right before step 5; in step 6, and before anything is put back, check that `schema_migrations` holds `0002_delete_results_before_2025.sql`.

Not verified: anything in live; power loss; the 30-day clean-up itself (its rule read, not run). CLAUDE.md changes: none. Nothing committed; no process left running; scratch folder left in place, made-up data only.

### Re-check (reviewer)

Opus, head 4e2fcb3, fix diff `b2fb8ed..4e2fcb3` (code in 71b3a9b). All trials on made-up folders in `/home/martin/.claude/jobs/d05adde3/tmp/recheck`, with TMPDIR pointed at a watched folder; live not opened.

**F1: FIXED** within the promise Martin chose.
- Live with 10 rows (4 old), `0001` recorded, plain `scripts/deploy.sh`: exit 1, "refused: migration 0002_delete_results_before_2025.sql deletes rows ... then: B4B_DELETE_OK=0002_delete_results_before_2025.sql scripts/deploy.sh"; file list, sizes, times and sqlite checksum identical before and after; no copy left in TMPDIR.
- Names `0002_delete_results_before_2025`, `...sql.bak`, `*`, `0002*`: each exit 1, live unchanged.
- `B4B_DELETE_OK=0002_delete_results_before_2025.sql scripts/deploy.sh` (the spec's form): exit 0, "applied: 0002...", rows 10 to 6, none old, `0002` recorded. Next plain deploy: exit 0, "applied: nothing".
- Add-only migration (ADD COLUMN, CREATE TABLE, CREATE INDEX) and a table rebuild: no name needed, exit 0, rows kept. DROP TABLE results: refused, live unchanged. A migration that errors: Python traceback, exit 1, live unchanged.
- Interrupted guard: Ctrl-C to the group and SIGTERM to bash: scratch folder removed both times, live unchanged.
- Tests: `tests/test_deploy_guard.py` run against b2fb8ed's `deploy.sh` (copy of the tree): 3 failed (the refusal tests), 4 passed (the ordinary-deploy tests). So they show the problem and the fix.
- Full suite: `env -u HASS_TOKEN python3 -m pytest -q -rA`: 28 passed, 0 failed, 0 skipped.

**New BLOCKING:** none.

**OTHER**
- R1 `scripts/deploy.sh:32` compares the total row count. A migration that deletes and adds the same number of rows passes without a name: tried `DELETE ... WHERE taken_on >= '2026-01-01'` plus two INSERTs, exit 0, two later results replaced, 10 rows before and after. Also an UPDATE that overwrites every score passes (not a deletion). Not reachable by this change (0002 only deletes); the test name "whatever its name and wording" claims more than the count shows.
- R2 `scripts/deploy.sh:16` opens live read-only, but on a WAL-mode database that still creates `app.sqlite-shm` and an empty `app.sqlite-wal` beside live (tried; main file checksum unchanged, refusal correct). Live is a copy of the repo database, which is in rollback-journal mode, so not expected today.
- R3 SIGKILL during the guard would leave the copy of live in `$TMPDIR` (folder mode 0700). Not tried.
- R4 spec.md step 5 does not spell the command; the script header (`deploy.sh:9`) and the refusal message do, and the trial with the spec's form worked. The rollback plan's "the next deploy would delete the four again" is now outdated in the safe direction: that deploy is refused.
- R5 The refusal message does not say "on a no, Revert first", which the compare run asked for.

Not verified: the real live folder (its journal mode and recorded migrations); power loss; SIGKILL. CLAUDE.md changes: none. No process of mine left running (one orphaned guard Python from the SIGTERM trial was stopped by its id).

### Security re-check (Fable)

Head 4e2fcb3, fix diff `b2fb8ed..4e2fcb3` (code in 71b3a9b: `scripts/deploy.sh:7-42`, `tests/test_deploy_guard.py`). Everything ran on made-up folders in `/home/martin/.claude/jobs/d05adde3/tmp/security-recheck`, each run with `B4B_LIVE` and `TMPDIR` pointed there; live was not opened. Full suite: `env -u HASS_TOKEN python3 -m pytest -q`: 28 passed, 0 failed, 0 skipped. **New BLOCKING: none. 5 OTHER.**

**1. F1: FIXED, within the promise Martin chose.**
- Main's code (`git archive origin/main`, 38003f0) deployed to a scratch live, two made-up old rows added, then this branch's `deploy.sh` with no name: exit 1, "refused: migration 0002_delete_results_before_2025.sql deletes rows from the live database. Nothing was deployed or changed. ...". Every file under live had the same checksum, size and modification time as before; `migrations/` in live still held only `0001`; the temporary folder was empty afterwards.
- Also refused, live unchanged each time: empty value, `0001_results.sql`, `0002`, `*`, `migrations/0002_...sql`, the name after a tab.
- The name given (also as one of two names): exit 0, "applied: 0002_delete_results_before_2025.sql", no old row left, `0002` recorded. The next plain deploy: "applied: nothing".
- The tests show the problem: `tests/test_deploy_guard.py` against b2fb8ed's `deploy.sh` in a scratch copy: 3 failed, 4 passed.
- A later migration that breaks on the copy stops the deploy before 0002 is applied to live (tried with 0002 named: exit 1, live unchanged). Before the fix, 0002 would have run first.

**2. The dry run itself.** With live in rollback-journal mode (what research.md:51 reports for live; not checked by me) it writes nothing beside live, takes only a read lock for the moment of the copy, and a reader that was open during the deploy kept reading. The copy sits in a `mktemp -d` folder, mode `drwx------`, and was gone after a refusal, a failed migration, SIGTERM, SIGINT and SIGHUP (bash first waits for the trial to end, 5 s in my slow case).
- S1, OTHER, `scripts/deploy.sh:12`: after SIGKILL the copy stays (tried twice: `tmp.*/try.sqlite`, 16384 bytes, folder `drwx------`). It is a full copy of live; killed before the deletion ran on it, it holds the old results. `/tmp` is on the disk and is emptied after 30 days or at a restart (`/usr/lib/tmpfiles.d/tmp.conf:11`), so such a copy could outlive the 7 days. Needs a kill within milliseconds on the real database. For the release run: after step 5, `ls -d /tmp/tmp.*/try.sqlite` must find nothing.
- S2, OTHER, `scripts/deploy.sh:16`: on a WAL-mode live the read-only open leaves `app.sqlite-shm` (32768 bytes) and an empty `app.sqlite-wal` beside it on a refused deploy, so "Nothing was deployed or changed" is not exact there. Main file unchanged; the next normal open removed both. An old row that was only in the `-wal` was still seen and refused.
- S3, OTHER, `scripts/deploy.sh:18`: while another process holds a write lock on live, the deploy hangs without end and without a message (stopped by me after 120 s and again after 25 s; before the fix: exit 1 "database is locked" after 5 s). Python's `backup` retries forever. Nothing is changed while it hangs.
- S4, OTHER, `scripts/deploy.sh:16`: with a journal left beside live by a writer that died, every deploy stops with "attempt to write a readonly database", also with the name. Live unchanged. Before the fix the update itself would have rolled the journal back; now someone must open the database once for writing.

**3. Getting past it.** Refused (tried, live unchanged): a delete fired by a trigger inside the migration, `DROP TABLE` alone, `DROP TABLE` plus `CREATE`, a table rebuild that keeps only the later rows, and a file name with spaces.
- S5, OTHER (not this deletion; the promise as worded is wider than the guard), `scripts/deploy.sh:20-22,32`: the guard compares one total over all tables. A migration that adds as many rows as it removes passes with no name, and the rows are gone from live. Tried: delete the 2 old rows and insert 2 others in `results`: exit 0, rows 1 and 2 gone. Delete 2 old rows and fill a new table with 2 rows: same. Delete all 4 results and add a 5-row lookup table: exit 0, all 4 gone. A trigger that removes one result for one row added elsewhere: gone. A delete that looks at the file name (`pragma_database_list` not like `%try.sqlite`): nothing on the copy, 2 rows gone on live. Also not seen, and outside the promise: an UPDATE that wipes values or moves Bram's rows to Anna, a trigger that deletes on a later insert, a delete that depends on the date, a delete from `schema_migrations` (tried: 0002 became pending again and the next plain deploy was refused). None of this is reachable with the migration in this change, which only deletes. Such a migration would be a later change to `migrations/`, a high-risk path with its own review and OK. Martin was told two limits; this is a third: tell him, or count per table as a follow-up (closes the cases with a second table, not the same-table one). The comment at `deploy.sh:7-8` and the test name "whatever its name and wording" claim more than the count shows.

**4. `B4B_DELETE_OK`.** Not set anywhere found: no hit in `~/.zshrc`, `~/.profile`, `~/.bashrc`, `~/.claude/settings.json`, `settings.local.json`, the crontab, `/etc/environment`, the user's systemd and environment.d folders, `~/AI/scripts`, `~/AI/docs`, `~/AI/skills`, `~/.claude/skills`, `~/.claude/agents`, or the two GitHub workflows (which deploy nothing). In the repo only `deploy.sh` and the guard's tests name it, and the tests strip it from their environment. It cannot be set too widely by accident: the value must be the exact file name as a whole word, and once that migration is recorded the name does nothing more. Left over, as Martin was told: the refusal prints the exact command, so a later run that follows it without his OK deletes; and a shell where the name was exported keeps it, which matters only if the whole backup is put back into live from that same shell.

Not verified: anything in live (journal mode, recorded migrations, that its four old rows are what 0002 removes); power loss; a kill before the deletion has run on the copy (my killed copies had already had it); the scenario report on pull request 13. CLAUDE.md changes: none (the refusal message carries the command). No process of mine is left running: one hung trial (S3) was stopped by its process ids. The scratch folder is left in place, made-up data only.

### Compare run (re-check)

Opus, head 4e2fcb3. Weighed: Re-check (reviewer) R1-R5, Security re-check (Fable) S1-S5, Gemini's re-check (`/home/martin/.local/state/gemini-jobs/audits/2026-12-17-delete-old-results-recheck.md`, "NO BLOCKERS", G1-G3). Trials on made-up live folders in `/home/martin/.claude/jobs/d05adde3/tmp/compare2` (main's code deployed first, 4 made-up old rows added, `TMPDIR` pointed there); live not opened. Full suite: `env -u HASS_TOKEN python3 -m pytest -q -rA -p no:cacheprovider`: 28 passed, 0 failed, 0 skipped. Guard tests against main's `deploy.sh`: 3 failed, 4 passed. **BLOCKING: 0.** Severity rule: no threat model; used the spec's "Without it, nothing is deployed" and what Martin was told.

| Finding | Sources | Label | Severity | What settles it |
|---|---|---|---|---|
| F1 fixed | reviewer, Fable; Gemini silent | confirmed | - | plain deploy: exit 1, every file's checksum unchanged; named: 10 to 6, `0002` recorded; next plain deploy "applied: nothing" |
| R1 = S5 = G1 net row count | all three | confirmed | OTHER | `deploy.sh:32`. `0003` deleting Bram's row 10 and adding one row: exit 0 without a name, row 10 gone |
| R2 = S2 WAL leaves `-shm`, `-wal` | reviewer, Fable | confirmed | OTHER | `deploy.sh:16`. Refused deploy on WAL live: 33k `-shm`, empty `-wal` left |
| R3 = S1 SIGKILL leaves the copy | reviewer (not tried), Fable | confirmed | OTHER | `deploy.sh:11-12`. Killed after the copy, before 0002 ran on it: `tmp.*/try.sqlite` 16k with all 10 rows, 4 old |
| S3 hang under a lock | Fable only | confirmed, EXCLUSIVE lock only | OTHER | `deploy.sh:18`. EXCLUSIVE: no output, `timeout 12` ended it (exit 124, copy removed); IMMEDIATE: refused at once |
| S4 journal left by a dead writer | Fable only | confirmed, fails closed | OTHER | `deploy.sh:16`. "attempt to write a readonly database" with and without the name, live unchanged |
| R4 step 5 does not spell the command | reviewer only | confirmed by reading | OTHER | spec.md step 5; `deploy.sh:9` and the refusal give it |
| R5 no "on a no, Revert first" | reviewer only | confirmed | OTHER | refusal text as printed above |
| G2 URI built by joining strings | Gemini only | confirmed, worse than stated | OTHER | `deploy.sh:16`. `B4B_LIVE=.../G#2`: guard opened a new empty file `.../G`, saw nothing, deploy deleted 4 with no name (10 to 6). Relative path: fails closed. Default live path has no `#`, `?` or `%` |
| G3 hint names only the first | Gemini only | confirmed, fails closed | OTHER | `deploy.sh:36-40`. Two deleting migrations: hint names 0002, then 0003 |
| Fable 4: `B4B_DELETE_OK` set nowhere | Fable only | not checked again | - | - |

**Q2.** Not blocking: 0002 only deletes and is caught. Hand-back must tell Martin of a third and fourth limit: a migration that adds as many rows as it deletes passes, and so does a live path containing `#` or `?`. Follow-up: count per table plus row ids, and `Path(...).resolve().as_uri()`.

**Q3.** No risk to live's data: S2-S4 change no row and stop the deploy; S1 needs a kill in milliseconds. The risk is a copy of the four outside the 7 days (S1). Release brief: before step 1, `ls` the live data folder shows no `-journal`, `-wal`, `-shm`; step 5 under `timeout 60`; after step 5, no `/tmp/tmp.*/try.sqlite`.

**Q4.** No spec change needed. The command goes in the release brief: `B4B_DELETE_OK=0002_delete_results_before_2025.sql scripts/deploy.sh`, from the main checkout, not exported. The rollback line "would delete the four again" is outdated only in the safe direction.

Not verified: live; the scenario report; Bash-tool timeout signal. CLAUDE.md changes: none. No process left; scratch left, made-up data only.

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
- Independent run after the fix slice (commit 71b3a9b): `env -u HASS_TOKEN python3 -m pytest -q`: 28 passed, 0 failed, 0 skipped (matches the builder's claim). `git diff --stat 271f705 HEAD`: only migrations/0002_delete_results_before_2025.sql, scripts/deploy.sh, tests/test_deploy_guard.py, docs/tasks/ files and docs/tasks/INDEX.md. Secrets: gitleaks on origin/main..HEAD after `git fetch origin`: 8 commits scanned, no leaks found. Dependencies: no dependency audit configured: not verified. `data/app.sqlite` sha256 unchanged by the run. /tmp listing identical before and after the run: no file left behind by the guard's scratch copy (deploy.sh uses `mktemp -d` with an EXIT trap).

## Lessons

## Open questions
All settled in spec.md (1: yes, kept 7 days; 2: confirmed by his wording; 3: origin of live rows 6-10 unknown, only live is touched; 4: one-time migration; 5: out of scope, stated). As asked by the researcher:
1. "For good": the four old rows also survive in no other place today (no backup, no git copy; see research.md d). Is that the wish, i.e. may a backup of the old rows be taken at all? Reference.md requires a backup before an irreversible live step, and that backup would hold the old rows.
2. Boundary: "before 1 January 2025" means `taken_on < '2025-01-01'`; the 2024-12-31 row (bram) goes and the 2025-01-01 row (bram, Music) stays. Confirm.
3. Live holds 10 rows, the repo's data/app.sqlite 5; the 5 extra rows (ids 6-10) exist only in live and four of them are the ones to delete. Where did they come from, and is the live database the only one to touch (repo data/app.sqlite has no old rows)?
4. Wanted as a one-off deletion, or as a rule that stays in the code (a migration runs again on any fresh or restored database that still has old rows)?
5. Is leaving the deleted rows in older disk blocks (not in the database file) acceptable for "for good"? (research.md g)

## Final report

## Hand-back

**Verdict:** done. A one-time database update that deletes the four results from before 2025 is ready in pull request 13. The deploy script now refuses to run that deletion unless the command names it. Merging deletes nothing: the release run takes a backup, tries the deletion on a copy, shows you the rows and asks for your OK first.

### Evidence
1. Scenario checks green on GitHub: yes (S1 to S6, X1, X2; no sign-off items)
2. Full suite run by someone who did not build it: yes (passed 28, failed 0, skipped 0)
3. Independent review: yes (1 blocking, fixed: after the merge any deploy would have deleted the four with no backup and no OK)
4. Second audit by Gemini: yes (Gemini read 2 of 2 changed files, and the diff; the first audit was refused 1 read: data/app.sqlite)
5. Anything changed in a check after the lock: no
6. Fixes read again by a reviewer: yes (reviewer, Fable security review, Gemini and a compare run: fixed, nothing new blocks)
What this does not show: the live database was never opened; everything ran on made-up copies.
How to try it: nothing changes until the deploy. Read `migrations/0002_delete_results_before_2025.sql` (5 lines) and the guard at the top of `scripts/deploy.sh`.

### Decision needed
Approve https://github.com/leviemartin/b4b-trial/pull/13 on GitHub: that accepts 1 to 3 and merges. The deletion itself still waits for your OK in the release run. Want one different? Say so here or choose "Request changes" there.
1. The change itself, with the deploy guard you allowed today (recommended: yes)
2. Guard limits, accepted for now: a later update that deletes and adds as many rows gets past the guard, and so does any deletion when the live folder's path contains `#` or `?`. This deletion is caught, and the live path has neither character. (recommended: yes, fix with follow-up a)
3. Follow-ups written as prompt files: (a) guard per table and a safe path, (b) the deploy takes its own backup, (c) backup and restore scripts named as high-risk paths, (d) a migration recorded in the same transaction as its changes

### Assumptions
- The S4 check uses invented scores that give your agreed figures, so the old live scores stay out of the public repo.
- The guard tries the pending updates on a temporary copy of live and compares row counts, instead of matching the text.
- The 2-hour time budget was passed by the clock, mostly while the guard question waited for you. I did not ask "cut scope or stop", because your answer had just set the scope.

### Not verified
- The spec page does not show the guard yet: it is a Claude Doc and the worker had no tool for it. spec.md in the pull request is current.
- Live itself: its journal mode and recorded updates. The release run checks for leftover journal files first and runs the deploy under a 60-second limit.
- Privacy: the spec's before-and-after figures, with the kept scores already public, nearly give away Bram's old scores. This is on main since the spec was merged, not new here.

### Totals
22 runs in the Runs table, 21 counted (run 4 is resumed by run 7, so only the last row counts): 1,066,365 tokens, 62 minutes of worker time. By the clock, first run start (about 01:51) to last run end (09:38 CET, 2026-12-17): about 7 h 47 min against the 2-hour budget.
