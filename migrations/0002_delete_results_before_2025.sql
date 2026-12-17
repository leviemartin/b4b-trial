-- One-time clean-up: delete every result taken before 1 January 2025 (31 December 2024 goes, 1 January 2025 stays).
-- BEGIN and COMMIT are here because app/db.py runs a file without a transaction: a failure halfway must delete nothing.
BEGIN;
DELETE FROM results WHERE taken_on < '2025-01-01';
COMMIT;
