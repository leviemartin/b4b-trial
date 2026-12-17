# Follow-up: the deploy script takes a backup by itself

Goal: `scripts/deploy.sh` makes a backup of the live database before it changes it, so no deploy can change live without a copy to go back to.

What is known: a deploy copies code and applies migrations to `~/tmp/b4b-trial-live` with no backup; the release run of the delete-old-results task takes one by hand. The compare run (pull request 13) tried a simple form that calls `scripts/backup.sh` and found it breaks `test_deploy_keeps_live_data`: two backups in one second are refused. A backup also holds any rows a later migration deletes, so it needs the same care as the 7-day promise made to Martin for the old results.

Files: `scripts/deploy.sh`, `scripts/backup.sh`, `tests/test_scripts.py`, `tests/test_deploy_guard.py`. A change to `scripts/` is Stop and ask; high-risk path.

Done looks like: a deploy onto an existing live database leaves one new file in `backups/` that opens and holds the same rows; no backup on the first deploy; two deploys in one second work (unique names or a skip when nothing is pending); a refused deploy takes none; tests for each. Made-up data only.
