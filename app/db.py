import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS = ROOT / "migrations"


def data_path():
    return Path(os.environ.get("B4B_DB", ROOT / "data" / "app.sqlite"))


def connect(path=None):
    return sqlite3.connect(path or data_path())


def migrate(conn):
    """Apply each migrations/NNNN_*.sql not applied yet, in order. Returns the names applied."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)")
    done = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}
    applied = []
    for sql in sorted(MIGRATIONS.glob("*.sql")):
        if sql.name in done:
            continue
        conn.executescript(sql.read_text())
        conn.execute("INSERT INTO schema_migrations (name) VALUES (?)", (sql.name,))
        conn.commit()
        applied.append(sql.name)
    return applied


if __name__ == "__main__":
    import sys

    target = sys.argv[1] if len(sys.argv) > 1 else None
    with connect(target) as conn:
        names = migrate(conn)
    print("applied: " + (", ".join(names) if names else "nothing"))
