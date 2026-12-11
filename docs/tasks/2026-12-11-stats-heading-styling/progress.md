# Stats heading styling

## Runs
Time budget: 2 hours

| run | worker | model | tokens | minutes | ended | outcome |
|---|---|---|---|---|---|---|
| 1 | researcher | sonnet | 37946 | 1 | 2026-12-11 16:06 UTC | done |

## Approach
Martin's answers (2026-12-11): lane standard rather than quick, because the size and colour are a style change. Spec: spec.md, waiting for his Approve on the spec pull request.

## Slices

## Running now

## Decisions
- Assumption (spec writer, run 2; Martin not asked): the browser tab title on the stats page also becomes "Your stats" (wording within intent).
- Assumption (spec writer, run 2): heading size 2.25rem and colour #1565c0 (the stylesheet uses rem and short hex colours).
- Assumption (spec writer, run 2): the style is scoped to the stats page only; the Results heading stays "Results", 1.5rem, #222.
- Assumption (spec writer, run 2): the h1 stays a bare `<h1>` so `scripts/smoke.py:26` keeps passing; the stats template's `<body>` gets a page class (mock-up used `class="stats-page"` and `.stats-page h1 { font-size: 2.25rem; color: #1565c0; }`). smoke.py is not changed.
- Mock-up (run 2): rendered from a scratch copy of the repo with that change, served on 127.0.0.1 only; browser read-out after: stats h1 36px, rgb(21, 101, 192), text "Your stats", title "Your stats"; results h1 24px, rgb(34, 34, 34), "Results". Screenshots outside git.

## Follow-ups
- CLAUDE.md's screenshot line (and the docstring of `scripts/preview.py`) says `file://`, but playwright-cli 0.1.19 blocks it; it needs a loopback `http://127.0.0.1` server.

## Review findings

## Test results

## Lessons

## Open questions

## Final report
