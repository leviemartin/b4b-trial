# Follow-up: backup and restore scripts become high-risk paths

Goal: CLAUDE.md's `High-risk paths:` line also lists `scripts/backup.sh` and `scripts/restore.sh`.

What is known: the line now reads `app/auth/`, `app/db.py`, `migrations/`, `scripts/deploy.sh`. The reference's high-risk list names "deletion, backup and restore, deploy settings". A change to the two scripts today gets only a standard lane. The Fable review (F4) found limits in `backup.sh` (copies the main file only, so a `-journal` or `-wal` beside it is missed).

Files: `CLAUDE.md` (the one line). A CLAUDE.md line must name the line it replaces: this edits the existing line, adding two paths, no new line. Check the lane check (reference.md, Lanes) on a change to `scripts/backup.sh` says high-risk afterwards.

Done looks like: the line lists both paths, the lane check reports high-risk for each, CLAUDE.md stays under 200 lines.
