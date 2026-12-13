# Stats heading styling

## Runs
Time budget: 2 hours

| run | worker | model | tokens | minutes | ended | outcome |
|---|---|---|---|---|---|---|
| 1 | researcher | sonnet | 37946 | 1 | 2026-12-11 16:06 UTC | done |
| 2 | spec-writer | opus | not recorded (old session) | – | 2026-12-11 | done |
| – | lookup(s) in the old session | – | not recorded (old session stalled; process stopped 2026-12-13) | – | – | – |
| 3 | lookup | haiku | figures not yet received | – | 2026-12-13 22:20 UTC | done: spec PR approved and merged |

## Approach
Martin's answers (2026-12-11): lane standard rather than quick, because the size and colour are a style change. Spec: spec.md, Martin approved and merged spec PR #1 on GitHub, 2026-12-13 22:19 UTC.

Checks (run 4, check-writer): S1 and S4 lock now (`Checks locked at:`); S2 and S3 drive the screen, so they are drafted in `drafts/` and lock only after Martin approves the rendered result (`Screen checks locked at:`). S1 and S4 locked: `Checks locked at: `b9e5d35136743cc630f6640d587cc372f1e00440`` (lock line committed in 1dab89f).

## Slices

## Running now

## Decisions
- Assumption (spec writer, run 2; Martin not asked): the browser tab title on the stats page also becomes "Your stats" (wording within intent).
- Assumption (spec writer, run 2): heading size 2.25rem and colour #1565c0 (the stylesheet uses rem and short hex colours).
- Assumption (spec writer, run 2): the style is scoped to the stats page only; the Results heading stays "Results", 1.5rem, #222.
- Assumption (spec writer, run 2): the h1 stays a bare `<h1>` so `scripts/smoke.py:26` keeps passing; the stats template's `<body>` gets a page class (mock-up used `class="stats-page"` and `.stats-page h1 { font-size: 2.25rem; color: #1565c0; }`). smoke.py is not changed.
- Check-writer (run 4): task branch `task/2026-12-11-stats-heading-styling` made from origin/main (1125f1c, the merged spec), as the brief says, not from the stale spec branch.
- Check-writer (run 4): S1 is `tests/test_pages.py::test_stats_page_heading_says_your_stats` (h1 text and tab title both "Your stats"). In the same file, the existing assertion `<h1>Stats</h1>` became `<h1>Your stats</h1>` (the spec's allow-list entry): once the file holds a locked check the builder's guard refuses any change to it, so the check-writer makes that change now.
- Check-writer (run 4): S4 is `tests/test_scripts.py::test_live_check_passes_after_deploying_the_new_heading`: deploy to a temporary live folder, the deployed copy's stats page has the new heading, then `scripts/smoke.py` passes. The "new heading" step is what makes it fail before the build; the smoke part alone already passes today.
- Check-writer (run 4): S2 and S3 are drafted in `drafts/page_style_checks.py` (a name the test guard and pytest do not take as a test file, so they are not locked or collected by the suite). They work out the h1's style from the stylesheet the page links, the way a browser cascades it (selector match, specificity, order, colour inheritance), with no browser and no new dependency. They read the `font-size` and `color` properties, not a `font:` shorthand. They render pages from the repo's made-up database read-only, because the `conn` fixture in `tests/conftest.py` is not visible outside `tests/`. They move to `tests/test_page_style.py` once Martin approves the rendered result.
- Check-writer (run 4): checked in a scratch copy outside the repo with the spec's mock-up change applied (`<body class="stats-page">`, `<h1>Your stats</h1>`, title, `.stats-page h1 { font-size: 2.25rem; color: #1565c0; }`): suite `15 passed`, drafts `2 passed`. With the bare `h1` rule made blue and big instead, S3 failed (`{'font-size': '2.25rem'} != {'font-size': '1.5rem'}`). Scratch copy removed.
- Mock-up (run 2): rendered from a scratch copy of the repo with that change, served on 127.0.0.1 only; browser read-out after: stats h1 36px, rgb(21, 101, 192), text "Your stats", title "Your stats"; results h1 24px, rgb(34, 34, 34), "Results". Screenshots outside git.

## Follow-ups
- CLAUDE.md's screenshot line (and the docstring of `scripts/preview.py`) says `file://`, but playwright-cli 0.1.19 blocks it; it needs a loopback `http://127.0.0.1` server.

- Flow tooling (run 4): the scenario report (`tools/scenario_report/scenario_report.py:256-270`) counts the `Checks locked at:` commit only when every scenario's check is in a test file at that commit, and it does not read a `Screen checks locked at:` line. With S2 and S3 in `drafts/` at the lock commit, it will list `lock#<sha>` ("where S2, S3 has no check in a test file") as a sign-off item on the feature pull request. Either Martin signs that off, or the tool learns the screen lock line.

## Review findings

## Test results
Run 4 (check-writer), before the build, on `task/2026-12-11-stats-heading-styling`:

`env -u HASS_TOKEN python3 -m pytest -q`: 3 failed, 12 passed, 0 skipped.
```
E       AssertionError: assert ['Stats'] == ['Your stats']
tests/test_pages.py:14: AssertionError
E       assert '<h1>Your stats</h1>' in '...<title>Stats</title>...<h1>Stats</h1>...'
tests/test_pages.py:20: AssertionError
E       AssertionError: the deployed stats page does not have the new heading
E       assert '>Your stats</h1>' in '...<h1>Stats</h1>...'
tests/test_scripts.py:50: AssertionError
FAILED tests/test_pages.py::test_stats_page_heading_says_your_stats - Asserti...
FAILED tests/test_pages.py::test_stats_page_shows_heading_and_own_scores - as...
FAILED tests/test_scripts.py::test_live_check_passes_after_deploying_the_new_heading
3 failed, 12 passed in 0.63s
```
The three fail because the heading still says "Stats". The second is the existing test, changed under the allow-list.

Screen check drafts (not locked), `env -u HASS_TOKEN python3 -m pytest -q docs/tasks/2026-12-11-stats-heading-styling/drafts/page_style_checks.py`: 1 failed, 1 passed, 0 skipped.
```
>       assert style["font-size"] == "2.25rem"
E       AssertionError: assert '1.5rem' == '2.25rem'
FAILED docs/tasks/2026-12-11-stats-heading-styling/drafts/page_style_checks.py::test_stats_heading_is_bigger_and_blue
1 failed, 1 passed in 0.03s
```
S2 fails because the heading is still 1.5rem. S3 (`test_results_heading_is_unchanged`) passes before the build: it checks that something stays the same, so it cannot fail first. It does fail when the shared `h1` rule is changed (scratch run, Decisions).

## Lessons

## Open questions

## Final report
