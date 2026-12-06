# Workpapers

A small, runnable Git, Bash, and Python playbook for agent-assisted code changes: task framing, phase-gated task records, verification receipts, and working-tree secret scanning, paired with redacted method reference pages in [docs/reference/](docs/reference/index.md). Everything in the runnable core uses zero external Python dependencies and stays backed by CI-tested scripts.

## What runs today

| Area | What exists today | Where to look |
| --- | --- | --- |
| Development workflow | Task framing, risk-based lanes, phase gates, test-first proof, and verification receipts | [Workflow guide](docs/workflow.md), [record fields](docs/task-state.md), `scripts/new-task.sh`, `scripts/check-workflow.sh` |
| Working-tree secret scan | Built-in token regexes, quoted secret assignments, and `--forbid-file` literal checks | `scripts/scan-secrets.py` |

## Method reference (documentation only)

The runnable core covers task records, phase gating, and working-tree secret scanning. Redacted method reference pages (source snapshot `2026-11-27`, reviewed `2026-12-06`) document the surrounding workflow without shipping private workstation configs or copying third-party skills:

| Page | Summary |
| --- | --- |
| [Method reference overview](docs/reference/index.md) | Boundary between Workpapers's MIT runnable core, documentation pages, and omitted workstation state. |
| [Review contracts and handoffs](docs/reference/review-and-handoffs.md) | PR sizing, fresh worktree isolation, builder vs driver handoffs, fixed Standards and Spec review, and completion states. |
| [Guardrails and harness layout](docs/reference/guardrails-and-harnesses.md) | Guarded local automation vs terminal-only remote writes, manifest config linking/rendering, secret limits, and task cleanup. |
| [Skill routing and provenance](docs/reference/skills-and-provenance.md) | Phase-based skill routing pattern, upstream skill collections linked by URL, and first-party skill roles. |

Maintained on a best-effort basis; GitHub Issues remain open with no support SLA.

## Quickstart

Use Git, Bash, and **Python 3.12+** (tested locally on Python 3.12 and 3.14, and in CI on `ubuntu-24.04` and `macos-latest`). Set your Git author name and email for local commits. Run these commands from the root of a fresh checkout.

### 1. Record the starting point

```sh
git switch -c example/lowercase-label &&
python3 -m unittest discover -s example &&
BASE="$(git rev-parse HEAD)" scripts/new-task.sh lowercase-label quick &&
scripts/check-workflow.sh .agents/tasks/lowercase-label.md
```

Expect one passing test and `PASS: lowercase-label lane=quick phase=frame`. The new record at `.agents/tasks/lowercase-label.md` already holds the base revision. Before editing, fill in its Intent, Scope, and Done when sections. The goal is for `normalize_label` to trim whitespace and return the label in lowercase. The scope is the two files in `example/`. The acceptance check is `python3 -m unittest discover -s example`.

### 2. Observe a failing test

Add this method inside `LabelTests` in `example/test_labels.py`:

```python
    def test_lowercases_the_label(self):
        self.assertEqual(normalize_label("  Build Report  "), "build report")
```

```sh
! python3 -m unittest discover -s example 2> .agents/receipts/lowercase-label/failing-test.txt &&
grep "FAILED (failures=1)" .agents/receipts/lowercase-label/failing-test.txt
```

Expect `FAILED (failures=1)` because the function returns `Build Report`. The block exits with an error if the test passes instead. In the record, set `phase: build` and `failing_test: .agents/receipts/lowercase-label/failing-test.txt`. Then run `scripts/check-workflow.sh .agents/tasks/lowercase-label.md` and expect `PASS`.

### 3. Fix and prove it

Change the return line in `example/labels.py` to `return value.strip().lower()`. Update the function's docstring to describe both operations.

```sh
python3 -m unittest discover -s example &&
cp .agents/receipts/template.md .agents/receipts/lowercase-label/verification.md
```

Expect two passing tests. Fill in the receipt at `.agents/receipts/lowercase-label/verification.md` with the base revision, the commands and exit codes from steps 2 and 3, any skipped checks, and your Git and Python versions. In the record, set `phase: prove`.

### 4. Commit and hand off

```sh
scripts/check-workflow.sh .agents/tasks/lowercase-label.md &&
python3 -m unittest discover -s example &&
python3 scripts/scan-secrets.py &&
git diff --check &&
git add example/labels.py example/test_labels.py &&
git commit -m "Normalize labels to lowercase" &&
git rev-parse HEAD
```

Expect `PASS` for the prove phase, two passing tests, and `OK: no plaintext secrets`, then the new commit ID. The block stops before committing if any check fails. Add the commit ID to the receipt, set `phase: done` in the record, and run the checker once more.

For handoff, give the reviewer the path of this exercise checkout, the task record, the receipt, and both commit IDs. The exercise fix and records are local to this checkout. Ask the reviewer to inspect the pinned diff and rerun the acceptance check here.

## Tools

| Command | What it does |
| --- | --- |
| `scripts/new-task.sh <slug> [lane]` | Creates `.agents/tasks/<slug>.md` from the template and its receipt folder. `BASE` and `CHANGE_TYPE` set those fields. |
| `scripts/check-workflow.sh <record>` | Confirms the fields are valid and required evidence paths exist as regular files for the record's lane and phase; it does not read file contents (a reviewer judges contents separately). `--all` checks every record. |
| `python3 scripts/scan-secrets.py` | Reports the file, line, and pattern name of likely credentials, never the value. Checks 8 built-in token regexes (on unquoted or quoted lines), quoted assignments to `password`/`passwd`/`secret`/`token`/`api_key` (12+ chars), and optional `--forbid-file` literal values across UTF-8 text under 5 MB. |
| `python3 -m unittest discover -s tests` | Tests the three scripts and runs this quickstart in a throwaway copy. CI runs it with the example tests and the scan on Linux and macOS. |

### What the secret scanner misses

Treat `scripts/scan-secrets.py` as a lightweight safety net, not proof:

- Git history (`.git` is skipped).
- Unquoted `KEY=value` assignments unless matched by `--forbid-file` or a built-in prefix.
- Unlisted credential formats, including Stripe `sk_live_` keys, Hugging Face `hf_` tokens, Telegram bot tokens, JWTs, database URLs with passwords, and generic high-entropy secrets.
- Values containing placeholder markers (`example`, `dummy`, `xxx`, etc.).
- UTF-16 or binary files, files over 5 MB, and skipped suffixes (`.png`, `.pdf`, `.zip`, etc.).

Records and receipts stay local: `.gitignore` excludes everything in `.agents/tasks/` and `.agents/receipts/` except the templates. Remove those lines if your team commits its records.

Use the [workflow guide](docs/workflow.md) and the [record fields](docs/task-state.md) for your next change.

## Security

See [SECURITY.md](SECURITY.md) for vulnerability reporting and scope limits.

## License

Released under the [MIT License](LICENSE).
