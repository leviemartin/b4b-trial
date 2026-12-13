Page: https://claude.ai/artifact/MKULHetHBFq9DaeYXWRipK

# Spec: stats page heading "Your stats", bigger and blue

Lane: standard (Martin chose standard over quick on 2026-12-11: the size and colour are a style change)
Sensitive data: yes (docs/BRIEF.md says Yes: made-up results of two users)
Time budget: 2 hours (first to last Runs row; past it, one question: cut scope or stop)
Live checks authorised: none beyond the repo's own live check after the deploy (`python3 scripts/smoke.py`)

## What you get

In your words: "on the stats page the heading "Stats" becomes "Your stats", and make it bigger and blue".

- The stats page heading reads "Your stats", and the browser tab says "Your stats" too.
- The heading is half as big again as today (2.25rem instead of 1.5rem) and blue (#1565c0), still bold.
- The mock-up in the page shows before and after, rendered from the real page and stylesheet with this change applied.

## What stays as it is

- The Results page: its heading stays "Results", same size (1.5rem) and colour (dark grey #222).
- Everything else on the stats page: the mean and median lines, the empty-list message, who sees what.
- The live check (`scripts/smoke.py`) is not changed and must keep passing.

## Mock-up

In the page above (the image is not in git). Rendered in a browser from the real stats and results pages and the real stylesheet, with only this change applied. Top: the stats page today. Middle: the stats page after. Bottom: the results page after, unchanged. The browser measured the new heading at 36px (2.25rem) in #1565c0, and the Results heading still at 24px (1.5rem) in #222.

## Scenarios

The Check column stays empty until the check-writer names each test.

| ID | Scenario | Check | May fake |
|---|---|---|---|
| S1 | You open the stats page and the heading says "Your stats" | `test_stats_page_heading_says_your_stats` | |
| S2 | On the stats page the heading is bigger and blue (2.25rem, #1565c0) | `test_stats_heading_is_bigger_and_blue` | |
| S3 | You open the results page and its heading is unchanged ("Results", 1.5rem, #222) | `test_results_heading_is_unchanged` | |
| S4 | After the deploy, the live check still passes | `test_live_check_passes_after_deploying_the_new_heading` | |

Checks locked at: `b9e5d35136743cc630f6640d587cc372f1e00440`

## Test changes allowed
- `tests/test_pages.py`: the assertion on `<h1>Stats</h1>` becomes "Your stats" (S1, the heading text changes)

## Stop and ask
- Deleting data.
- Spending money or adding a paid service.
- Anything in production (deploy settings, production data).
- Logins and access rules.
- A change to the data structure.
- A new dependency.
- Messages to real people.
- Switching real devices (heating, locks, alarms).
- Changing a locked check or the lint, type or test settings.
- Anything visual not in the approved mock-up.
- This task adds: any change to the Results page, to `scripts/smoke.py` or to `scripts/preview.py`.

## Assume and record
- Anything else a revert undoes, such as names, wording within the spec's intent, internal structure, test data and the order of slices: decide, carry on, log it under Decisions in progress.md.
- Recorded for this task (you were not asked; reject any of them on the pull request):
  - The browser tab title also becomes "Your stats" (wording within intent).
  - Size 2.25rem and colour #1565c0, in the units and short colour codes the stylesheet already uses.
  - The new style applies to the stats page only; the Results heading stays as it is.
  - The heading stays a plain heading so the live check keeps passing; the stats page gets its own page marker that the new style hangs on.

## Out of scope
- The repo's screenshot instructions (CLAUDE.md, and the note at the top of `scripts/preview.py`) say to open the preview files as `file://`; the browser tool now blocks that and needs a local `http://127.0.0.1` server. Listed as a follow-up.

## Proposed removals from CLAUDE.md
- None. Research checked every path CLAUDE.md names; all exist.

## Proposed additions
- None. The screenshot line fix is the follow-up above, not part of this approval.

## Your answers
- 2026-12-11: lane standard rather than quick, because the size and colour are a style change.
