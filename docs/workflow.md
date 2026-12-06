# Workflow

This guide covers Workpapers's development workflow: framing a change, choosing a risk-based lane, proving behavior with tests and receipts, and handing off a fixed revision for review.

## Frame the change

Write down what the user needs, what is in scope, and an observable result that proves the change. Record the base revision. For changes to shared state or public surfaces, identify what the change could expose or break and add a check for the important risk.

Create the record with `scripts/new-task.sh <slug> <lane>`. The [field reference](task-state.md) describes what it holds.

## Choose a lane

The lane decides which evidence `scripts/check-workflow.sh` requires before each phase. Choose the lowest lane that is honest: a typo or local rename is `quick`; a shared parser, a schema change, or a concurrency fix is not.

| Lane | Phases | Use when |
| --- | --- | --- |
| `quick` | frame, build, prove, done | A local, reversible change with a cheap test. |
| `standard` | frame, impact (optional), build, prove, review, done | A normal feature or fix. |
| `high-risk` | frame, impact, build, prove, review, interrogate, done | Shared state, public interfaces, data formats, security, money, migrations, or concurrency. |
| `unattended` | frame, impact (optional), build, prove, review, interrogate (optional), done | A long run, or a reviewer who picks up after you step away. It also needs a decision trail. |

Set `phase` in the record as you enter each phase, then run the checker. It lists every missing file, including evidence an earlier phase should have left. Never set `phase: done` before the required evidence files exist; the checker confirms required file paths exist, and a reviewer still judges their contents. If you skip an optional phase or change lanes, say why in the record.

## Build and prove it

For a behavior change, add a test that fails for the expected reason. Make the smallest change that passes it, then run the checks that cover the affected behavior. For documentation or configuration, run an executable check of the edited content and exercise the instructions that a reader follows. Save the exact commands, exit codes, and any skipped checks.

## Review a fixed revision

Give the reviewer the base and head, the agreed outcome, the source environment, and the verification receipt. Ask them to check both the implementation and how it meets the task. For a finding, record the trigger, expected result, and observed result. Rerun affected checks after a fix and update the reviewed revision.

## Hand off and publish

Tell the next person what changed, where to find the evidence, and what action remains. Track local verification, independent review, publication, and checks in the published environment as separate results. Get the repository maintainer's approval for publication. Record what you verified from a fresh clone when the change is public.

For redacted reference notes on review contracts, command guardrails, multi-harness configuration, and upstream skill provenance, see [the method reference](reference/index.md).
