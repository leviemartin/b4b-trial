#!/usr/bin/env bash
# Restore a backup into an empty folder only, as <folder>/app.sqlite; it never touches the database in use.
# Usage: scripts/restore.sh <backup file> <empty folder>
set -euo pipefail
backup=${1:?usage: restore.sh <backup file> <empty folder>}
dest=${2:?usage: restore.sh <backup file> <empty folder>}
[ -f "$backup" ] || { echo "no backup at $backup" >&2; exit 1; }
if [ -e "$dest" ] && [ -n "$(ls -A "$dest")" ]; then
  echo "$dest is not empty; restore only into an empty folder" >&2; exit 1
fi
mkdir -p "$dest"
cp "$backup" "$dest/app.sqlite"
echo "restored: $dest/app.sqlite"
