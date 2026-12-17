# Follow-up: deploy guard compares per table and row ids

Goal: `scripts/deploy.sh`'s guard stops any pending migration that removes a row from live, not only one that lowers the total row count, and it opens live read-only for any path.

What is known (findings R1, S5, G1, G2 of pull request 13's re-checks):
- The guard copies live, runs each pending migration on the copy and compares one total row count (`deploy.sh` around lines 16-32). A migration that deletes and adds as many rows passes without `B4B_DELETE_OK`; tried: delete two later results plus two INSERTs, exit 0, rows gone.
- The read-only address is built by joining strings. With `B4B_LIVE` containing `#` or `?` the guard opens a different, empty file, sees nothing, and a deleting migration runs with no name. The default live path has neither character.
- The test name "whatever its name and wording" claims more than a count shows.

Files: `scripts/deploy.sh`, `tests/test_deploy_guard.py`. `scripts/` is a high-risk path: needs Martin's OK in the spec.

Done looks like: the guard compares, per table, the set of row ids (primary keys) before and after each pending migration and refuses when any id is gone; it builds the read-only address with `Path(...).resolve().as_uri()`. New tests, each red before the change: delete-and-add equal numbers (same table and a second table), and a live path containing `#`. Existing 7 guard tests and the full suite stay green. Use made-up data only; never touch the live folder.
