# Method reference

> **Documentation only:** These reference pages describe the author's broader private workstation workflow around agent-assisted engineering. None of the patterns, host tooling, or external skill collections described in this folder are shipped as runnable code in Workpapers.
>
> **Source snapshot:** Private setup commit dated `2026-11-27`, reviewed against working configuration on `2026-12-06`.

## Boundary with the runnable core

Workpapers intentionally splits into two parts:

1. **Runnable core (MIT-licensed, CI-tested here):** Phase-gated task records, bash and Python workflow helpers (`scripts/new-task.sh`, `scripts/check-workflow.sh`), working-tree secret scanning (`scripts/scan-secrets.py`), templates under `.agents/`, and the `example/` walkthrough.
2. **Method reference (`docs/reference/`):** Redacted engineering notes explaining how review contracts, guarded execution boundaries, multi-harness configuration, and upstream skill provenance fit together in practice.

## Reference pages

| Page | Covers |
| --- | --- |
| [Review contracts, handoffs, and completion states](review-and-handoffs.md) | Issue-to-PR sizing, fresh worktree isolation, builder vs driver separation, fixed Standards and Spec review rules, finding classes, completion states, and cold re-entry prose. |
| [Command guardrails, secret boundaries, and multi-harness layout](guardrails-and-harnesses.md) | Guarded local automation vs human-only remote writes, review dispatch approvals, external worker limits, manifest-driven `$HOME` linking and rendering, excluded state, and task-scoped resource cleanup. |
| [Skill routing and upstream provenance](skills-and-provenance.md) | Phase-based skill loading, upstream skill repositories referenced by link rather than copied, first-party helper skills, and license separation. |

## What is intentionally omitted

To keep this public repository clean and safe for outsiders, four categories from the private workstation setup are never included:

- Personal memory notes, session transcripts, and workstation-specific paths or hostnames.
- Live credentials, environment files, OAuth state, TLS material, and machine trust caches.
- Direct copies of third-party skill repositories or downstream skill trees.
- Host-level runtime sandboxing scripts and container egress tooling, which live separately in [breakwater](https://github.com/youzaina001/breakwater).
