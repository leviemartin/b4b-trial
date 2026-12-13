# Plan: stats page heading "Your stats", bigger and blue

Spec: spec.md (approved, spec PR #1). Lane: standard. Branch: `task/2026-12-11-stats-heading-styling`.
Last good commit: `dbae311de218ef28ec58b7ef983de7f99ea1d829` (locked checks S1, S4 and the S2/S3 drafts, before any build).
Lane check on the files below: `LANE: standard`, exit 0.

## Slice 1: new heading text, stats page marker, scoped style

Goal: the stats page heading and tab title read "Your stats"; on the stats page only, the heading is 2.25rem and #1565c0, still weight 600. The Results page, `scripts/smoke.py` and `scripts/preview.py` stay as they are.

Files:
- `templates/stats.html`: `<title>` and `<h1>` text become "Your stats"; the `<body>` gets the page class `stats-page`. The `<h1>` stays bare (no attributes), so `scripts/smoke.py` and the locked S1 assertions keep matching.
- `static/app.css`: one new rule after the `h1` rule, `.stats-page h1` with `font-size: 2.25rem` and `color: #1565c0`, written as longhand properties in the file's one-rule-per-line style. The shared `h1` rule is not touched.
- The task folder (progress.md, this plan) is committed with this slice.

Failing tests first: already written and committed by the check-writer; the builder writes none and changes none.
- S1 `tests/test_pages.py::test_stats_page_heading_says_your_stats` (locked) and the allow-listed `test_stats_page_shows_heading_and_own_scores`: fail today on "Stats".
- S4 `tests/test_scripts.py::test_live_check_passes_after_deploying_the_new_heading` (locked): fails today on the deployed heading.
- S2 `test_stats_heading_is_bigger_and_blue` in `drafts/page_style_checks.py` (draft): fails today on 1.5rem.
- S3 `test_results_heading_is_unchanged` in the same draft: passes today and must still pass (it fails if the shared `h1` rule is changed).
The builder confirms the first three fail before editing (the tester's baseline run shows it too).

Done-check: the suite shows 15 passed, 0 failed, 0 skipped; the drafts show 2 passed, 0 failed, 0 skipped. `git diff --stat dbae311 -- . ':!docs/tasks'` lists only `templates/stats.html` and `static/app.css`; nothing under `tests/`, `scripts/` or `templates/results.html` changed, and the drafts file is unchanged.
Done-check command: `env -u HASS_TOKEN python3 -m pytest -q && env -u HASS_TOKEN python3 -m pytest -q docs/tasks/2026-12-11-stats-heading-styling/drafts/page_style_checks.py`

Not in this slice: moving S2 and S3 into `tests/test_page_style.py` and their lock line. That waits for Martin's OK on the rendered result (SKILL.md steps 6 and 10).
