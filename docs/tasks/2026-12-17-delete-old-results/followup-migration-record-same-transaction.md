# Follow-up: a migration is recorded in the same transaction as the migration

Goal: `app/db.py` writes the `schema_migrations` record inside the same transaction as the migration's own changes, so a failure between the two cannot leave a migration applied but unrecorded (finding F2).

What is known: `app/db.py` lines 25-27 run the file (which holds its own BEGIN/COMMIT) and write the record afterwards. Tried on made-up databases: with the record refused, the update exits 1, the old rows stay deleted and only `0001` is recorded; an old row put back and a second update deletes it again. The deletion migration `0002_delete_results_before_2025.sql` has its own BEGIN/COMMIT, which a change here must handle (run files without their own transaction, or strip them).

Files: `app/db.py`, `migrations/0001_results.sql`, `migrations/0002_delete_results_before_2025.sql`, `tests/`. `app/db.py` and `migrations/` are high-risk paths: Martin's OK and the full review lane.

Done looks like: a new test, red first, where the record insert is refused and nothing of the migration remains; the 28 existing tests stay green (the locked checks in `tests/test_delete_old_results.py` are not edited); the migration is never applied twice. Made-up data only.
