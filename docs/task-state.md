# Task record fields

Each task has one record at `.agents/tasks/<slug>.md`, created by `scripts/new-task.sh` from [the template](../.agents/tasks/template.md). The front matter holds the fields that `scripts/check-workflow.sh` reads. The body holds the intent, scope, done predicate, and next action.

```markdown
---
task: lowercase-label
lane: quick
phase: build
change_type: behavior
base: main
created: 2026-11-29T18:00:00Z
impact: .agents/receipts/lowercase-label/impact.md
failing_test: .agents/receipts/lowercase-label/failing-test.txt
check:
verification: .agents/receipts/lowercase-label/verification.md
review: .agents/receipts/lowercase-label/review.md
interrogate: .agents/receipts/lowercase-label/interrogate.md
trail: .agents/receipts/lowercase-label/decisions.tsv
---
```

## Fields

- `task`: the slug, matching the file name.
- `lane`: `quick`, `standard`, `high-risk`, or `unattended`. See [the workflow](workflow.md#choose-a-lane).
- `phase`: `frame`, `impact`, `build`, `prove`, `review`, `interrogate`, or `done`. Set it when you enter a phase.
- `change_type`: `behavior` needs `failing_test`; `docs` and `config` need `check`, the output of an executable check of the edited content.
- `base`: the branch or commit the work starts from.
- `created`: UTC timestamp recorded when `scripts/new-task.sh` creates the file.
- `impact`: a note on what the change could break outside the diff.
- `failing_test`: saved output of the test that failed before the fix.
- `check`: saved output of the content or configuration check.
- `verification`: the receipt with commands, exit codes, and skipped checks.
- `review`: the report for the pinned diff.
- `interrogate`: the result of an adversarial second review that tries to break the change.
- `trail`: a decision log for long or unattended work.

Relative paths follow the rule in [What the checker proves](#what-the-checker-proves). The template pre-fills default receipt paths for `impact`, `verification`, `review`, `interrogate`, and `trail`, and leaves `failing_test` and `check` empty until you record the file you produced. The checker only enforces paths required by the current lane and phase; it reports an empty required path as `no path recorded` and a missing file as `not found`.

## What each phase requires

`failing_test` below means `check` when `change_type` is `docs` or `config`.

| Phase | Files that must exist |
| --- | --- |
| `frame` | none |
| `impact` | `impact` |
| `build` | `failing_test`, plus `impact` for `high-risk` |
| `prove` | `failing_test`, `verification`, plus `impact` for `high-risk` |
| `review` | `failing_test`, `verification`, `review`, plus `impact` for `high-risk` |
| `interrogate` | `failing_test`, `verification`, `review`, `interrogate`, plus `impact` for `high-risk` |
| `done` | `failing_test`, `verification`; `review` unless `quick`; `impact` and `interrogate` for `high-risk`; `trail` for `unattended` |

## What the checker proves

It checks that the fields are valid, that `task` matches the file name, and that every file the current phase requires exists as a regular file. It does not read the files. A reviewer still judges whether the evidence supports the change.

A path may be wrapped in one pair of quotes. For a record in `.agents/tasks/`, relative paths resolve against the folder that holds `.agents/`; for a record anywhere else, against the current directory. `--all` fails when the folder holds no records besides the template, because nothing was checked. That is the case in a fresh clone, where records are ignored by Git.

## Rules

- Add to the record as the work moves. Do not rewrite earlier notes.
- If the lane changes, record why and update `lane`.
- If you skip an optional phase, record why.
- Keep the done predicate falsifiable. "Works" is not one; "exits 0 and prints X" is.
