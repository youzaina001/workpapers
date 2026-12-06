# Project instructions

- Read the task record before editing. Confirm the outcome, the starting revision, and the check that will prove the change.
- Create a record with `scripts/new-task.sh <slug> <lane>`. Run `scripts/check-workflow.sh <record>` each time you change its `phase`.
- For behavior changes, write a failing test at the public boundary, make the smallest fix, and run the relevant suite.
- Use `python3 -m unittest discover -s example` to check the example and `python3 -m unittest discover -s tests` after changing `scripts/`.
- Run `python3 scripts/scan-secrets.py` before each commit.
- Save commands, exit codes, and skipped checks in a local verification receipt. Record the commit IDs used for any review.
- Ask the repository maintainer before sending work to external reviewers or publishing it. Keep credentials and private session logs out of the repository.

See [the workflow](docs/workflow.md), [the record fields](docs/task-state.md), and [the quickstart](README.md).
