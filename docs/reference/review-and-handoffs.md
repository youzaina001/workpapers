# Review contracts, handoffs, and completion states

> **Documentation only:** This page describes the author's private workflow conventions as prose documentation; no scripts or harnesses in Workpapers enforce these review steps automatically.
>
> **Source snapshot:** Private setup commit dated `2026-11-27`, reviewed against working configuration on `2026-12-06`.

## Issue-to-PR sizing and worktree isolation

Workpapers runs in plain Git, while the surrounding workflow applies a stricter branching and PR unit model:

- **`quick` vs tracked lanes:** Small, local, reversible `quick` fixes remain issue-less. Multi-unit `standard` or `high-risk` work starts from an issue-to-PR plan where each issue states one problem, why it matters, expected behavior, acceptance checks, exclusions, dependencies, and open design choices.
- **One review unit per PR:** Each PR bundles one coherent change with its tests, callers, configuration, and documentation so a reviewer can hold the whole unit in mind. Unrelated cleanups split into follow-up units.
- **Fresh worktrees from remote base:** Every new task starts in a dedicated git worktree branched from the latest remote default branch rather than editing the primary checkout directly.
- **Remote squash-merge discipline:** Feature branches target the default branch through pull requests (typically `gh pr merge --squash --delete-branch`), avoiding local non-fast-forward merges into the default branch. Once every commit in a secondary worktree is contained in the remote base and the tree is clean, the worktree is removed while keeping its branch reference if needed.

## Builder handoff and fresh-driver separation

Implementation and review deliberately separate into two roles:

1. **Builder:** Starts from a failing test at the public boundary (or an executable content/configuration check for documentation and config edits), makes the smallest change that passes it, runs relevant suites, typechecks, and changed user flows, records any unrun checks as incomplete, commits locally, and ends with a structured `HANDOFF: INTENT` note covering:
   - Concrete change and rationale
   - Immutable base and head commit IDs (or source hashes)
   - Spec and verification receipt paths
   - Excluded dirty files untouched in the working tree
   - Test coverage and explicit next action
2. **Fresh driver:** A clean agent session or human reviewer picks up from the pinned revision, owns independent review and quality gates, applies trivial doc/cleanliness fixes only with re-verification, and hands substantive code fixes back to a builder (creating a new pinned revision).
3. **Documentation-only exception:** Pure documentation edits keep their executable content/link check and a compact verification receipt, without opening a separate dual-axis review unless the maintainer asks for one.
4. **Live process rule:** A driver supervising a background gate checkpoints state cleanly and waits for exit confirmation before parking or ending a turn; it never stops while owning a running gate process.

## Fixed review contract

Before dispatching an independent review, the driver locks the exact scope:

- **Pinned revision range:** Fixed base, head, and resolved merge-base commit IDs.
- **Inputs and environment:** Spec or task-record pointer, intended interpreter/runtime environment, excluded dirty files, executed checks, and known limitations.
- **Budget and identity:** Explicit time and tool limits, plus the reviewer harness, model, and reasoning effort when observable (otherwise recorded as `unknown`).

Reviews split into two parallel axes:

- **Standards axis:** Does the diff obey repository coding conventions, error handling, clarity, and test discipline?
- **Spec axis:** Does the diff satisfy every accepted requirement and boundary condition without silent scope creep? (If no written spec exists, the Spec axis is marked explicitly as skipped rather than silently assumed.)

Every review finding is classified into one of three buckets so heuristics are not confused with proven bugs:

| Classification | Required evidence |
| --- | --- |
| **Reproduced defect** | Concrete trigger, violated requirement, observed failure output, pinned revision, and smallest runnable counterexample. Confirmed missing test coverage becomes a regression check at the public boundary. |
| **Specification gap** | Exact quote of the missing or conflicting requirement paired with the decision needed from the maintainer. |
| **Untested concern** | States which verification evidence is missing; never reported as a demonstrated runtime defect. |

## Separate completion states

Progress across environments is never collapsed into a single "done" claim:

| Completion state | What establishes it | What it cannot prove |
| --- | --- | --- |
| **Local verification** | Commands, exit codes, and receipts run in the local checkout or clean export. | Does not prove remote CI, hosted environment health, or user understanding. |
| **Independent review** | Review report over pinned commit IDs checking Standards and Spec separately. | Does not establish maintainer acceptance or production readiness. |
| **Remote publication** | Pushed commits, PR merge commits, or created repository metadata on GitHub. | Does not verify that hosted workflows actually ran cleanly. |
| **Hosted verification** | Observed GitHub Actions / CI run status and job conclusions against the published revision. | Does not cover unexercised manual workstation paths. |
| **Maintainer / learner mastery** | Owner review, approval, or direct exercise completion. | Cannot be satisfied by agent test output alone. |

## Cold re-entry communication style

When returning across parallel sessions or multiple repositories, progress notes follow a low-load format:

- Open with a concise recap naming what was worked on, why, and where it stands.
- Anchor messages explicitly with repository name, branch, and PR number.
- State choices in plain language without opaque shorthand or backwards callbacks, asking one self-contained decision at a time (background, options, tradeoffs, recommendation).
- Write every terminal step using absolute paths so commands run safely from any directory.
