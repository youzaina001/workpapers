# Command guardrails, secret boundaries, and multi-harness layout

> **Documentation only:** This page summarizes how the author structures agent permissions, multi-tool config linking, and secret boundaries privately. Workpapers ships only the working-tree secret scanner (`scripts/scan-secrets.py`) as executable code.
>
> **Source snapshot:** Private setup commit dated `2026-11-27`, reviewed against working configuration on `2026-12-06`.

## Guarded autonomous execution

Routine local engineering steps run without repetitive permission prompts, while irreversible remote writes and destructive operations stay gated behind command-level deny rules:

- **Allowed locally inside active projects:** Reading files, searching code, running local test suites and linters, editing source files in task worktrees, creating local commits, and running `git fetch`, `git pull`, and read-only `git` / `gh` status inspections (`pr view`, `issue list`, `repo view`, `run list`).
- **Reserved for the maintainer's own terminal:** `git push`, deleting remote branches, opening/merging/commenting on pull requests or issues, publishing packages, cloud infrastructure apply/delete actions, sending email, `gh api` write/raw API calls, and destructive local operations (`git reset --hard`, `git clean`, `git rebase`, `git commit --amend`, `rm -rf`, database drops, `docker compose down`).
- **No workaround retries:** When a guard blocks a command, execution stops and prints the exact copyable command with absolute paths for the maintainer rather than routing around the block via API calls, wrappers, scripts, or alternate flags.

## Delegation and review approval boundaries

Multi-agent work separates implementation helpers from independent review dispatches:

- **Explicit review dispatch gate:** Before launching independent review agents, the coordinator names the review scope, target harness, model, reasoning effort, and time limit and waits for maintainer approval.
- **Native delegation first:** Coding harnesses use their native subagent and team mechanisms inside inherited sandbox and deny limits.
- **Optional external multi-CLI orchestration:** When parallelizing bounded tasks across separate terminal CLI agents from the maintainer's own shell (never nested inside another harness sandbox), an orchestrator enforces a recursion guard (`DELEGATION_DEPTH=1`), hard timeouts, a structured five-section handoff prompt (role guardrail, objective, scope, verification command, output format), separate git worktrees for parallel writers, and quota cooldown failover. Worker results are judged strictly from actual diffs and test runs, never from agent summaries.

## Manifest-driven multi-harness configuration

Rather than maintaining drifting per-tool copies of prompts, rules, and skills, one private configuration repository acts as a single source of truth managed by an installer with three mapping modes:

| Mode | Mechanism | Purpose |
| --- | --- | --- |
| `link` | File symlink into `$HOME` | Keeps shared rules, workflow policy, shell profiles, and tool policies synchronized across editors and CLIs. |
| `linkdir` | Directory symlink into `$HOME` | Shares local rule sets, hooks, and read-only helper scripts directly from version control. |
| `render` | Template expansion into mode-`0600` target files | Substitutes `${VAR}` placeholders at install time from a local `0600` env file or session secret manager (such as Bitwarden), leaving literal `$ENV_VAR` shell lookups untouched so tokens never enter Git. |

Supporting mechanisms keep drift visible without touching unrelated files:

- **Compatibility aliases:** Tool-specific instruction paths symlink to one shared rules file so multiple coding agents read the same personal standards and workflow contract.
- **Canonical skill fan-out:** A single canonical skills tree links per-skill into each CLI's skills folder while leaving vendor-managed plugins and `.system` directories untouched.
- **Idempotence, backups, and self-tests:** Before replacing an unexpected existing target, the installer moves it to a timestamped backup directory under `$XDG_STATE_HOME`. A non-writing `--check` mode flags drift, and a local test suite exercises symlinking, rendering, JSON/JSONC/TOML syntax parsing, skill frontmatter validity, and secret scanning inside a throwaway `HOME`.

## Secret, state, and runtime boundaries

Three layers keep credentials, private state, and untrusted agent execution separate:

1. **Excluded from Git:** Environment secret files (`mode 0600`), harness auth tokens and OAuth caches, TLS keys and certificates, machine-local trust stores, SQLite databases, session histories, backups, and personal memory notes never enter version control.
2. **Working-tree scan check:** Before committing, `scripts/scan-secrets.py` (optionally paired with `--forbid-file` pointing at the maintainer's local env file) prints file, line, and pattern name without echoing secret values. Because it only inspects UTF-8 working-tree text under 5 MB and skips `.git`, it serves as a pre-commit net alongside host-level push protection rather than an exhaustive scanner.
3. **Runtime sandboxing separation:** Containerized execution, read/write mount scoping, and default-deny egress policies for coding agents live separately in [breakwater](https://github.com/youzaina001/breakwater).

## Disposable test resource hygiene

When tasks spin up test Compose projects, containers, local dev servers, or temporary scratch directories, they are registered under the task slug and torn down selectively by task ID once verification finishes, avoiding broad recursive deletes that could collide with concurrent sessions.
