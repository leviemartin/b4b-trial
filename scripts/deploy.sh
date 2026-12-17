#!/usr/bin/env bash
# Deploy: copy the code to the live folder (default ~/tmp/b4b-trial-live, or $B4B_LIVE), keep its data, then apply any new
# migration to the live database. The live database starts as a copy of data/app.sqlite the first time only.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
live=${B4B_LIVE:-$HOME/tmp/b4b-trial-live}
# Guard: when live already has a database, try the migrations it has not had yet on a throwaway copy of it. If one of
# them removes rows, stop here, before anything is copied or changed, unless the command names it:
#   B4B_DELETE_OK="<migration file name>" scripts/deploy.sh      (several names: separated by spaces)
if [ -e "$live/data/app.sqlite" ]; then
  scratch=$(mktemp -d)
  trap 'rm -rf "$scratch"' EXIT
  deleting=$(cd "$root" && python3 - "$live/data/app.sqlite" "$scratch/try.sqlite" <<'PY'
import sqlite3, sys
from app import db
src = sqlite3.connect("file:" + sys.argv[1] + "?mode=ro", uri=True)
conn = sqlite3.connect(sys.argv[2])
src.backup(conn)
src.close()
def rows():
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' AND name != 'schema_migrations'")]
    return sum(conn.execute('SELECT count(*) FROM "%s"' % t).fetchone()[0] for t in tables)
conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)")
done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations")}
for sql in sorted(db.MIGRATIONS.glob("*.sql")):
    if sql.name in done:
        continue
    before = rows()
    conn.executescript(sql.read_text())
    conn.execute("INSERT INTO schema_migrations (name) VALUES (?)", (sql.name,))
    conn.commit()
    if rows() < before:
        print(sql.name)
PY
)
  for name in $deleting; do
    case " ${B4B_DELETE_OK:-} " in
      *" $name "*) ;;
      *) echo "refused: migration $name deletes rows from the live database. Nothing was deployed or changed. It needs Martin's OK and a backup first, then: B4B_DELETE_OK=$name scripts/deploy.sh" >&2; exit 1 ;;
    esac
  done
fi
mkdir -p "$live/data"
for part in app templates static migrations scripts; do
  rm -rf "${live:?}/$part"
  cp -r "$root/$part" "$live/$part"
done
[ -e "$live/data/app.sqlite" ] || cp "$root/data/app.sqlite" "$live/data/app.sqlite"
(cd "$live" && B4B_DB="$live/data/app.sqlite" python3 -m app.db)
git -C "$root" rev-parse HEAD > "$live/RELEASE" 2>/dev/null || echo unknown > "$live/RELEASE"
echo "deployed $(cat "$live/RELEASE") to $live"
