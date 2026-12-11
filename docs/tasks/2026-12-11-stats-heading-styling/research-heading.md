# Research: how the stats heading works today

Goal (Martin): on the stats page the heading "Stats" becomes "Your stats", bigger and blue. Lane: standard. Branch `claude/stats-heading-styling-4cdb40`, clean at start; no one else's uncommitted changes.

## Where the heading is and how it is styled
- `templates/stats.html:9`: `<h1>Stats</h1>`, no class or id. `templates/stats.html:5`: `<title>Stats</title>` (the browser tab title, a separate string).
- `templates/results.html:9`: `<h1>Results</h1>`, also bare `h1`, same stylesheet. `templates/results.html:5`: `<title>Results</title>`.
- `app/pages.py:10-11` `_render` only fills `{body}` in the template; the heading is not built in Python. `app/pages.py:21-26` `stats_page`; the heading text is never in Python.
- `static/app.css` is 2 lines in total:
  - line 1: `body { font-family: system-ui, sans-serif; margin: 2rem; color: #222; }`
  - line 2: `h1 { font-size: 1.5rem; font-weight: 600; color: #222; }`
- Today: 1.5rem, weight 600, colour `#222`. The rule is a bare element selector, so it hits both pages. Changing that rule would also change the "Results" heading, which Martin did not ask for. The change must be scoped to the stats page only: a class on the stats `<h1>` (for example `<h1 class="stats-heading">`) plus a `.stats-heading { ... }` rule below line 2, or a body class. Templates have no placeholder for the title, so a class in `stats.html` is the smallest way. This is a decision for the spec writer, not Martin.

## Other "Stats" occurrences
- `tests/test_pages.py:8`: `assert "<h1>Stats</h1>" in html`. This test will fail after the text change and must be updated. Its name is `test_stats_page_shows_heading_and_own_scores`. If the h1 gets a class, the exact string `<h1>Your stats</h1>` stops matching too, so the assertion needs the same shape as the new markup (or a looser check such as `>Your stats</h1>`). A spec "Test changes allowed" entry is needed for `tests/test_pages.py` (the guard refuses fewer assertions and changed checks; reference.md "spec.md: test changes allowed").
- `scripts/smoke.py:26`: only checks that `<h1>` and `Mean:` are present; it does not look at the text or at a bare `<h1>`, so `<h1 class=...>` would FAIL it (`"<h1>" not in html`). Needs attention if the h1 gets a class: either keep a bare `<h1>` (style through a wrapper, e.g. `body.stats h1`, or an id on something else) or change smoke.py's check. `scripts/smoke.py` is also run by `tests/test_scripts.py:29-38` against a deployed copy, so the test would catch it.
- `scripts/preview.py`: no heading text; renders pages as they are. `app/messages.py:1` `EMPTY_STATS` ("No scores to average yet.") unaffected. `CLAUDE.md` mentions "stats page" only as a name. `docs/BRIEF.md:3` same. Nothing else contains "Stats" (grep of the whole tree outside `.git`, `tools`).
- The `<title>Stats</title>` was not named in the request. Open question below.

## Tests and baseline
- `env -u HASS_TOKEN python3 -m pytest -q` in the worktree: `13 passed in 0.41s`. Failed 0, skipped 0 (the output line shows no failures or skips).
- Stats-page tests: `tests/test_pages.py:6-10` (heading and scores), `:13-15` (empty message), `:32-34` (unknown token). No CSS or colour test exists anywhere; `tests/test_scripts.py` covers deploy plus smoke, backup and restore only.

## CSS conventions
- Everything is in `rem` for sizes (`margin: 2rem`, `font-size: 1.5rem`), hex colours in the three-digit short form (`#222`; no other colour is used yet), no CSS variables, no media queries, one rule per line, no comments.
- Suggested values (a proposal, not a design): `font-size: 2.25rem` (1.5x the current 1.5rem; 2rem would be the mild option) and a blue that is readable on white, e.g. `color: #1565c0` (contrast against white about 5.7:1, above the 4.5:1 AA minimum; I computed this by hand, not with a tool, so treat it as unverified). Keep `font-weight: 600` unchanged.

## Preview / screenshot
- `python3 scripts/preview.py <scratch folder>` works: wrote `stats-anna.html`, `stats-bram.html`, `results-anna.html`, `results-bram.html` plus `static/app.css`, in the scratchpad `preview/` folder; `git status` shows nothing from it. Stats page for anna shows `<h1>Stats</h1>`, Mean 7.2, Median 7.5 (note the tests use a different conn fixture, where anna's mean is 8.0).
- Surprise: the CLAUDE.md says to open them as `file://`, but `playwright-cli` 0.1.19 (the pinned version) blocks it: `Error: Access to "file:" protocol is blocked`. What worked: a loopback-only server (`python3 -I -m http.server 8765 --bind 127.0.0.1` run from the preview folder), `playwright-cli -s=statsheading-r1 open http://127.0.0.1:8765/stats-anna.html`, then `screenshot --filename=<scratch>/before-stats.png`, then `close` of that session only; the server was stopped afterwards (checked with `ps`). The browser logged one console error: favicon 404, harmless. A computed-style read-out of the h1 was run but its value did not show in the output I kept, so the 1.5rem/#222 figures come from the CSS file, not from the browser. Baseline screenshot: `/tmp/claude-1000/-home-martin-tmp-b4b-trial--claude-worktrees-stats-heading-styling-4cdb40/13877d08-2b6d-46d4-b46d-18bc00367a10/scratchpad/before-stats.png` (outside git). The CLAUDE.md screenshot line should say `http://127.0.0.1` rather than `file://` (proposed fix below).

## Rules check (repo CLAUDE.md)
- It names the test command, its needs (Python 3.12, pytest), the layout, the rule (no user sees another's results), security paths (`app/auth/`, `app/results.py`, `app/db.py`, `migrations/`), high-risk paths (`app/auth/`, `app/db.py`, `migrations/`, `scripts/deploy.sh`), deploy recipe, live check, backup/restore, screenshot tool, default branch. No dependency audit or threat model (stated).
- This change touches `templates/stats.html`, `static/app.css`, `tests/test_pages.py` and maybe `scripts/smoke.py`: none is a security or high-risk path. Lane standard is consistent. `docs/BRIEF.md` says "Sensitive data: Yes" (made-up results), so the spec line is `Sensitive data: yes`; this does not move a visual change into a risky lane.
- Everything CLAUDE.md names exists (checked `app/stats.py`, `messages.py`, `pages.py`, `auth/`, `results.py`, `db.py`, `migrations/`, `scripts/*`, `tools/scenario_report/`, `.github/workflows/`). Proposed removals: none. Proposed fix: the Screenshot line (`file://` is blocked by playwright-cli 0.1.19; use a loopback `http.server`).
- `docs/PROJECT.md` does not exist; no row to set.

## Opened task
- Folder `docs/tasks/2026-12-11-stats-heading-styling/` with `progress.md` (headings, Runs empty), INDEX row added with `researching` (the `due` column already existed). Uncommitted, as `?? docs/tasks/2026-12-11-stats-heading-styling/` and ` M docs/tasks/INDEX.md`.

## Questions only Martin can answer
1. Should the browser tab title `<title>Stats</title>` (`templates/stats.html:5`) also become "Your stats"? Recommended: yes, so the page says one thing; it is wording a revert undoes, so the spec writer may also assume it and record it.
2. How much bigger and which blue? Recommended: 2.25rem and `#1565c0`; the mock-up will show it and he approves it there.
3. Only the stats heading, and "Results" stays as it is? Recommended: yes (the request says the stats page).
