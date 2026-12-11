"""Write the stats and results pages for both made-up users as plain HTML files, with the stylesheet, into a folder,
for a screenshot (Playwright CLI opens them as file://). Usage: python3 scripts/preview.py <folder>"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import pages  # noqa: E402

out = Path(sys.argv[1]).resolve()
(out / "static").mkdir(parents=True, exist_ok=True)
shutil.copy(ROOT / "static" / "app.css", out / "static" / "app.css")
for user in ("anna", "bram"):
    for name, render in (("stats", pages.stats_page), ("results", pages.results_page)):
        html = render(f"token-{user}").replace('href="/static/', 'href="static/')
        (out / f"{name}-{user}.html").write_text(html)
print(f"preview: {out}/{{stats,results}}-{{anna,bram}}.html")
