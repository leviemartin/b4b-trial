#!/usr/bin/env bash
# Deploy: copy the code to the live folder (default ~/tmp/b4b-trial-live, or $B4B_LIVE), keep its data, then apply any new
# migration to the live database. The live database starts as a copy of data/app.sqlite the first time only.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
live=${B4B_LIVE:-$HOME/tmp/b4b-trial-live}
mkdir -p "$live/data"
for part in app templates static migrations scripts; do
  rm -rf "${live:?}/$part"
  cp -r "$root/$part" "$live/$part"
done
[ -e "$live/data/app.sqlite" ] || cp "$root/data/app.sqlite" "$live/data/app.sqlite"
(cd "$live" && B4B_DB="$live/data/app.sqlite" python3 -m app.db)
git -C "$root" rev-parse HEAD > "$live/RELEASE" 2>/dev/null || echo unknown > "$live/RELEASE"
echo "deployed $(cat "$live/RELEASE") to $live"
