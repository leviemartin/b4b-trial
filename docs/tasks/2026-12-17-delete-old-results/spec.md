Page: https://claude.ai/artifact/G2ex7ceX2VzgB56beNdrpo

# Spec: delete the test results from before 2025

Lane: high-risk (permanent deletion of live data)
Sensitive data: yes (docs/BRIEF.md says Yes: made-up results of two users)
Time budget: 2 hours (first to last Runs row; past it, one question: cut scope or stop)
Live checks authorised: only the repo's own check after the deploy, `python3 scripts/smoke.py`

## What you get

In your words: "Delete every test result from before 1 January 2025 from the live database, for good. Nobody needs them any more."

- Four of the 10 live results go, two of Anna's and two of Bram's. Six stay, three each.
- For 7 days after that, one backup still holds the four, so you can get them back. Then the backup is removed, and only then are they gone for good.
- You get a calendar entry for the day the backup is due to go.

The four results that go:

| Number | User | Date |
|---|---|---|
| 6 | Anna | 2023-03-14 |
| 7 | Bram | 2023-03-15 |
| 8 | Anna | 2024-06-03 |
| 9 | Bram | 2024-12-31 |

Their subjects and scores are left out here because this repo is public. You see the full rows before you OK the deletion.

The figures on the stats page change, as you agreed:

| User | Mean now | Mean after | Median now | Median after |
|---|---|---|---|---|
| Anna | 7.3 | 7.2 | 7.5 | 7.5 |
| Bram | 6.8 | 7.5 | 7.0 | 8.0 |

## What stays as it is

- Every result dated 1 January 2025 or later. One of Bram's is from exactly that day, and it stays.
- The pages, the calculations, who sees what, and the backup and restore scripts. The deploy script too, except for the guard below.
- This is a one-time clean-up. Results that turn old later are not deleted.

## Scenarios

The Check column stays empty until the check-writer names each test. All tests use made-up databases in temporary folders, never the live one.

| ID | Scenario | Check | May fake |
|---|---|---|---|
| S1 | After the deletion, every result from before 1 January 2025 is gone, for both users | `test_every_result_from_before_2025_is_gone_for_both_users` | |
| S2 | A result from 31 December 2024 goes; a result from 1 January 2025 stays | `test_31_december_2024_goes_and_1_january_2025_stays` | |
| S3 | Every later result is still there, with the same user, subject, score and date | `test_every_later_result_is_still_there_unchanged` | |
| S4 | With the same scores as live, the stats page shows mean 7.2 and median 7.5 for Anna, and mean 7.5 and median 8.0 for Bram | `test_stats_page_shows_the_agreed_figures_for_both_users` | |
| S5 | Running the update a second time changes nothing more | `test_a_second_update_changes_nothing_more` | |
| S6 | A database without old results loses nothing | `test_a_database_without_old_results_loses_nothing` | |
| X1 | After the deletion, Anna sees only her own results and Bram only his | `test_after_the_deletion_each_user_sees_only_their_own_results` | |
| X2 | If the deletion fails halfway, every result is still there and the deletion is not recorded as done | `test_a_deletion_that_fails_halfway_leaves_every_result_and_is_not_recorded` | |

Checks locked at: `271f705c287c663d636c4401995927cf994ad564`

## The step that cannot be undone

Your Approve on the finished change puts it on main. It does not delete anything: the deletion happens at the deploy, and that waits for a separate OK from you. The release run does this, in this order:

1. Take a backup with the live folder's own `scripts/backup.sh`, and show that it holds all 10 results.
2. Restore that backup into an empty folder and try the deletion on that copy.
3. Show you the exact rows that would go. If they are not exactly the four above, stop and ask.
4. Ask for your OK in the question dialog. Without it, nothing is deployed.
5. Deploy, with the command naming the deletion, which the deploy guard requires. This deletes the four results from live. Without that name the deploy stops before it changes anything.
6. Run `python3 scripts/smoke.py`, then count the live results without changing anything: 6 in total, 3 each, none from before 2025.
7. Fill in the two lines under "The 7-day check", set the date in the task list, and make your calendar entry.

## The 7-day check

- Backup file: `/home/martin/tmp/b4b-trial-live/backups/<time>.sqlite` (exact name filled in by the release run)
- Remove it on: 7 days after the deletion (date filled in by the release run)

On that day this one file is removed, and a check shows it is gone. Approving this spec approves removing that file and no other. If you have asked for the results back by then, the file stays until you say otherwise.

## Rollback plan

Reverting the pull request does not bring the results back. They come back only from the backup, within the 7 days, and putting anything into live needs your OK first.

- **Recommended: put back only the four results.** Restore the backup into an empty folder with `scripts/restore.sh`, then copy the four rows from there into live. Newer results stay, and the next deploy leaves the four alone, because live remembers that the deletion has already run.
- **If the whole live database must be replaced by the backup:** first revert the pull request and deploy that, then put the backup in place. The backup does not know the deletion ever ran, so with the change still in the code the next deploy would delete the four again. Results added after the backup are lost this way.
- **If the live check fails after the deploy:** you get one question at once, with the revert link and the choices above. Nothing is rolled back without your OK.

After the 7 days there is no way back.

## Test changes allowed

None.

## Stop and ask

- Deleting data.
- Spending money or adding a paid service.
- Anything in production (deploy settings, production data).
- Logins and access rules.
- A change to the data structure.
- A new dependency.
- Messages to real people.
- Switching real devices (heating, locks, alarms).
- Changing a locked check (except the correction a reviewer's ruling asks for) or the lint, type or test settings.
- Anything visual not in an approved mock-up.
- This task adds:
  - Any deploy to live before your OK in step 4. Once this change is on main, a deploy that names the deletion deletes the four results, and the deploy script takes no backup itself. A deploy that does not name it now stops instead of deleting.
  - Rows to delete that are not exactly the four above, or a backup that does not hold all 10 results.
  - Putting anything back into live.
  - Removing any file other than the one backup named above.
  - Any change to `app/`, `templates/` or `scripts/`, except `scripts/deploy.sh` for the deploy guard only (Martin, 2026-12-17: "Yes, add the guard (Recommended)").

## Assume and record

- Anything else a revert undoes, such as names, wording within the spec's intent, internal structure, test data and the order of slices: decide, carry on, log it under Decisions in progress.md.
- Decided by the orchestrator, not by you (reject any of them on the pull request):
  - The cutoff follows your wording: 31 December 2024 goes, 1 January 2025 stays.
  - The deletion is one new database update (a migration) that runs completely or not at all, applied by the normal deploy. It is not a one-off script, because a migration is reviewed, tested and recorded.
  - It is a one-time clean-up, not a recurring rule.
- Assumed by the spec writer: files in this public repo name the four results by number, user and date only, never by subject or score. The release run shows you the full rows in the session only.

## Out of scope

- Traces on the disk. Deleted data can linger in unused parts of the disk until it is overwritten. This work does not wipe those.
- The records of the Claude sessions on this computer. The research session printed the four results, and the release run will show them to you again. This work does not delete those records.

## Proposed removals from CLAUDE.md

- None.

## Proposed additions

- None. One possible line is under Follow-ups.

## Follow-ups

Proposals from the research. You have not decided on these, and approving this spec does not approve them.

- The deploy script could take a backup by itself before it changes the live database.
- The high-risk paths in CLAUDE.md do not name `scripts/backup.sh` and `scripts/restore.sh`; they could be added.

## Your answers

- 2026-12-17, when to delete the backup, the only remaining copy of the four results: "After 7 days". You can get the results back for a week, and you get a calendar entry for the day the backup is due to go.
- 2026-12-17, whether the changed figures are what you want: "Yes, let them change".
- 2026-12-17, whether the deploy script may get a guard against deleting live results without your OK: "Yes, add the guard (Recommended)". About 10 lines plus a test, in the same pull request.
- Not asked yet: your OK for the deletion itself. The release run asks for it (step 4).
