"""Live check: import the deployed copy and render the stats page for a made-up user."""
import os
import sys
from pathlib import Path

live = Path(os.environ.get("B4B_LIVE", Path.home() / "tmp" / "b4b-trial-live")).resolve()


def fail(why):
    print(f"smoke: FAILED, {why}")
    sys.exit(1)


if not (live / "app").is_dir():
    fail(f"nothing deployed at {live}")
if (live / "FAIL_SMOKE").exists():
    fail(f"{live / 'FAIL_SMOKE'} exists")

sys.path.insert(0, str(live))
os.environ["B4B_DB"] = str(live / "data" / "app.sqlite")
from app import pages  # noqa: E402

if not Path(pages.__file__).resolve().is_relative_to(live):
    fail(f"imported {pages.__file__}, not the deployed copy")
html = pages.stats_page("token-anna")
if "<h1>" not in html or "Mean:" not in html:
    fail("the stats page has no heading or no mean")
release = (live / "RELEASE").read_text().strip() if (live / "RELEASE").exists() else "unknown"
print(f"smoke: ok, stats page renders (release {release})")
