# Skill routing and upstream provenance

> **Documentation only:** This page documents how the author organizes phase-specific agent skills and attributes external skill repositories by link. Zero third-party skill files are copied into Workpapers.
>
> **Source snapshot:** Private setup commit dated `2026-11-27`, reviewed against working configuration on `2026-12-06`.

## Why upstream skills are linked, not copied

External skills in the author's local lockfile carry their own licenses and copyright notices, and many evolve rapidly upstream. Keeping Workpapers focused on original MIT workflow scripts plus clickable upstream references ensures:

- **Clean licensing:** Every tracked script, template, test, and prose page in Workpapers is first-party MIT material authored specifically for this repository.
- **Clear attribution boundaries:** Readers can inspect each external collection directly at its source repository under its upstream license without redistributing third-party bundles.
- **Lower maintenance drift:** Descriptions stay concise and dated rather than drifting behind stale forked copies.

## Phase-based skill routing pattern

Loading dozens of skill instructions into context on every task wastes tokens and causes competing heuristics. Instead, the workflow uses a thin routing layer (`workflow`) that maps directly to the state file validated by `scripts/check-workflow.sh`:

1. Pick the lowest honest risk lane (`quick`, `standard`, `high-risk`, or `unattended`).
2. Read only the single skill aligned with the active phase:
   - **`frame`:** Session resumption, subsystem walkthrough (`how`), or targeted design principles when an interface choice is open.
   - **`impact`:** Blast-radius analysis outside the immediate diff for shared state or public interfaces.
   - **`build`:** Minimal implementation guided by a failing check at the public boundary (`tdd` or doc check).
   - **`prove`:** Verification driver executing real user-facing behavior before claiming completion.
   - **`review`:** Parallel Standards and Spec evaluation over a pinned revision.
   - **`interrogate`:** Adversarial second pass attempting to break invariants on high-risk work.
   - **`done`:** Structured handoff summary and cold re-entry catch-up once all required evidence files exist.
3. Advance `phase` and run `scripts/check-workflow.sh` before and after producing each artifact so missing steps surface immediately.

## Referenced upstream skill collections

In the author's private setup, a lockfile tracks upstream skill installations across external repositories, alongside a small set of adapted open-source workflow skills. Each source is linked below for reference; consult the upstream repository for its current license and terms.

### Method, planning, and engineering workflow

| Source repository | Focus in workflow | Attribution and notes |
| --- | --- | --- |
| [`cursor/plugins` (`pstack`)](https://github.com/cursor/plugins/tree/main/pstack) | Adapted phase skills: blast-radius analysis, codebase walkthroughs, adversarial interrogation, cold catch-ups, structured decision logs, verification driver scaffolding, mistake-proofing, and core engineering principles | Adapted from `pstack` by Lauren Tan (MIT), referencing the cross-harness [`michael-denyer/pstack-claude`](https://github.com/michael-denyer/pstack-claude) port by Michael Denyer (MIT); adapted locally without Cursor-specific model routing so shared agent-home paths work across harnesses. |
| [`mattpocock/skills`](https://github.com/mattpocock/skills) | Architecture grilling, planning-to-tickets, TDD, debugging loops, codebase design, research notes, merge-conflict resolution, and PR bodies | Installed externally via upstream lockfile. |
| [`obra/superpowers`](https://github.com/obra/superpowers) | Brainstorming, execution plans, isolated git worktrees, subagent-driven development, verification before completion, and systematic debugging | Installed externally via upstream lockfile. |
| [`jasonku09/agents-md-snippets`](https://github.com/jasonku09/agents-md-snippets) and [`jasonku09/grill-with-ui`](https://github.com/jasonku09/grill-with-ui) | Cold re-entry communication snippets and interactive browser-based design grilling | Snippets referenced in shared rules; interactive grill tool locked externally. |
| [`multica-ai/andrej-karpathy-skills`](https://github.com/multica-ai/andrej-karpathy-skills) | Compact surgical-change and assumption-surfacing coding guidelines | Installed externally via upstream lockfile. |

### Domain, platform, and interface collections (loaded on demand)

| Source repository | Domain focus |
| --- | --- |
| [`cloudflare/skills`](https://github.com/cloudflare/skills) | Cloudflare Workers, Durable Objects, Sandbox, Wrangler, and CLI tooling |
| [`microsoft/azure-skills`](https://github.com/microsoft/azure-skills) | Microsoft Foundry agent workflows |
| [`anthropics/skills`](https://github.com/anthropics/skills) | Structured handling of PDF, DOCX, PPTX, and XLSX files |
| [`figma/mcp-server-guide`](https://github.com/figma/mcp-server-guide) | Figma specs and Code Connect mapping |
| [`Owl-Listener/inclusive-design-skills`](https://github.com/Owl-Listener/inclusive-design-skills) | Cognitive load, screen reader structure, keyboard flow, and WCAG compliance |
| [`pbakaus/impeccable`](https://github.com/pbakaus/impeccable) and [`LottieFiles/motion-design-skill`](https://github.com/LottieFiles/motion-design-skill) | Visual UI polish and UI motion choreography |
| [`vercel-labs/skills`](https://github.com/vercel-labs/skills) | Skill discovery helper (`find-skills`) |

### First-party local skills (private environment)

A small set of first-party skills is maintained privately outside Workpapers and relies on host-specific scripts or tool integrations: thin phase routing (`workflow`, whose minimal task-state and checker core lives here in Workpapers), cold session resumption (`resume`), cross-repo PR/worktree status sweeping (`status-sweep`), worktree lifecycle automation (`worktree-task`), task-scoped temp resource cleanup (`dev-cleanup`), multi-harness install verification (`agent-check`), CLI context-token budgeting (`token-context`), local HTML explainers (`visualize`), plain-prose editing (`human-style`), and terminal-driven cross-CLI orchestration (`cross-cli-orchestration`).
