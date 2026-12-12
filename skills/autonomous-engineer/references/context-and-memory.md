# Context Management and Persistent Memory

Manage context deliberately so long or repeated engineering work stays accurate without polluting prompts or inventing unsupported memory mechanisms.

---

## Five Distinct Context Layers

Keep these categories strictly separated:

| Layer | Scope | Source of Truth | Lifespan |
| :--- | :--- | :--- | :--- |
| 1. **Current task context** | Active bug/feature, hypothesis, open checklist, diffs | Current conversation, `update_steps`, working tree | Current task only |
| 2. **Repository architecture** | Modules, entry points, data flow, build/test commands | Repository code, configs, `README.md`, `AGENTS.md` / `GEMINI.md` | Project-wide (verify against code) |
| 3. **Persistent engineering decisions** | Architectural trade-offs, invariants, known constraints, recurring gotchas | Project docs (`docs/`, ADRs, `.agents/` rules) or user-approved artifacts | Long-lived (project-scoped) |
| 4. **User preferences** | Global workflow style, reporting format, personal tooling habits | Global `~/.gemini/config/` plugins, skills, and rules | Machine-wide (user-scoped) |
| 5. **Temporary debugging state** | Stack traces, scratch scripts, command output, intermediate logs | Terminal output or `<Artifact Directory Path>/scratch/` | Ephemeral (do not persist into repo/rules) |

Never mix global user preferences (Layer 4) into project-specific architecture files (Layers 2–3), and never bake project-specific details into global rules or skills.

---

## What to Persist vs. Never Persist

### Worth Persisting (when creating project docs, ADRs, or task artifacts)
- Confirmed architectural decisions and why alternatives were rejected.
- Established repository conventions and invariants not obvious from a single file.
- Known build/test commands, environment prerequisites, and tricky project constraints.
- Recurring pitfalls or edge cases verified during real debugging.
- Decisions from completed work that constrain follow-up tasks.

### Never Persist
- Raw or bulky terminal output and stack traces.
- Full copies of source files (link to paths and symbols instead).
- Redundant restatements of standard programming knowledge.
- Unverified guesses or hypotheses that were not confirmed.
- Secrets, API keys, passwords, tokens, private URLs, or sensitive user data.

---

## Antigravity-Native Persistence Mechanisms

Use only mechanisms actually supported by Antigravity:
- **Repository rules (`AGENTS.md`, `GEMINI.md`, `.agents/rules/`)**: Only update when the user asks to document persistent project rules — never silently write project-specific config files into a user's repo without intent.
- **Conversation Artifacts (`<Artifact Directory Path>/*.md`)**: Use for substantial plans, architecture reports, audit summaries, or multi-stage experiment logs within a conversation.
- **Scratch directory (`<Artifact Directory Path>/scratch/`)**: Use for temporary helper scripts, repro harnesses, or intermediate outputs rather than cluttering the repository.
- **Workspace docs (`docs/`, `README.md`, code comments)**: Prefer concise, structured documentation in the repo's established location when documenting permanent architecture changes as part of a task.

---

## Checkpoint and Resume

For substantial work that spans sessions or context compaction, use a conversation artifact or an existing, user-approved project note. Keep it short:

- **Identity:** workspace root, branch, and revision used as the baseline.
- **Scope:** active goal, acceptance criteria, and user changes that must be preserved.
- **State:** milestones done or pending, key decisions with file/symbol references, and current blockers.
- **Evidence:** last relevant check commands and results, linked rather than copied logs, plus the next check or edit.

On resume, confirm workspace identity, re-read applicable project rules, inspect Git status and relevant diffs, and reconcile stale or ambiguous notes before editing. Maintain durable project knowledge (architecture, decisions, conventions, constraints, test instructions, known debt) in the project's existing docs when requested or within scope; do not make hidden writes or copy it into the global plugin.

## Retrieval and Source-of-Truth Discipline

1. Before starting a new task or resuming work, inspect the current repository state (`git status`, relevant files, project rules) rather than assuming earlier conversation summaries or notes are still accurate.
2. **Code always wins over memory.** Whenever prior notes, docs, or earlier turns conflict with the actual repository files or command outputs, trust the actual repository files and update stale assumptions immediately.
3. Keep context lean: read targeted line ranges, search with `rg`, and delegate broad read-only surveys to `codebase-investigator` (or `research`) when scanning many files would clutter the main conversation context.
