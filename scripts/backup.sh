#!/usr/bin/env bash
# Copy the database to backups/<time>.sqlite beside it (Amsterdam time). Usage: scripts/backup.sh [database file]
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
db=${1:-$root/data/app.sqlite}
[ -f "$db" ] || { echo "no database at $db" >&2; exit 1; }
mkdir -p "$root/backups"
out="$root/backups/$(TZ=Europe/Amsterdam date +%Y%m%d-%H%M%S).sqlite"
[ -e "$out" ] && { echo "$out exists; wait a second and run it again" >&2; exit 1; }
cp "$db" "$out"
echo "backup: $out ($(wc -c < "$out") bytes)"
