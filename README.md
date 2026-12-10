# Autonomous Engineer Plugin for Google Antigravity

A global, repository-agnostic Antigravity plugin that transforms Google Antigravity into an autonomous, terminal-capable senior software engineering agent inspired by Claude Code's working philosophy.

## Installation

Install directly from GitHub with the Antigravity CLI:

```bash
agy plugin install https://github.com/RaktimArjo/Antigravity_kinda_acts_like_claude
```

Or clone and install locally:

```bash
git clone https://github.com/RaktimArjo/Antigravity_kinda_acts_like_claude
agy plugin install ./Antigravity_kinda_acts_like_claude
```

Verify the installation:

```bash
agy plugin list
```

## What Is Bundled

| Component | Path | Behavior |
| :--- | :--- | :--- |
| **Plugin Manifest** | `plugin.json` | Registers the plugin globally across all workspaces. |
| **Global Operating Rule** | `rules/AGENTS.md` | Always active while the plugin is enabled. Sets the core engineering identity, safety boundaries, and triggers the skill for engineering tasks. |
| **Main Skill & Scripts** | `skills/autonomous-engineer/` | Progressive-disclosure 6-phase workflow (`SKILL.md`), 6 modular runbooks (`references/*.md`), and zero-dependency helper scripts (`scripts/repo_snapshot.py`, `scripts/diff_hygiene.py`). |
| **Slash-Command Skills** | `skills/{review,verify,debug,security-audit}/SKILL.md` | Focused slash commands (`/review`, `/verify`, `/debug`, `/security-audit`) that orchestrate the bundled scripts and specialist subagents on demand. |
| **SessionStart Hook** | `hooks.json`, `hooks/session-start.py` | Runs once at conversation startup to inject a compact Git, stack/script, CI, migration, and local-rule snapshot with zero per-tool-call latency. |
| **Specialist Subagents** | `agents/*.md` | Five scoped custom subagents: `codebase-investigator`, `implementation-engineer`, `test-engineer`, `security-reviewer`, and `code-reviewer`. |

## Activation and Usage

- **Automatic while enabled:** `rules/AGENTS.md` is loaded automatically across every workspace whenever this plugin is enabled, and the `SessionStart` hook preloads a compact repo snapshot at the start of each session.
- **Slash-command invocation:**
  - `/autonomous-engineer` — Full 6-phase engineering workflow for features, refactors, and investigations.
  - `/review` — Runs `diff_hygiene.py` plus parallel `code-reviewer` and `security-reviewer` passes on uncommitted changes or a branch diff.
  - `/verify` — Dispatches `test-engineer` to discover and run real tests, type checks, linters, and builds.
  - `/debug` — Runs the 9-step reproduce → trace → hypothesis → minimal fix → verify debugging protocol.
  - `/security-audit` — Runs a read-only auth, permissions, RLS/SQL migration, and secrets audit with explicit verification depth.
- **Toggle on/off:** Manage the plugin from the Antigravity **Customizations** page; disabling the plugin turns off its global rule, skills, hook, and specialist subagents together as a single unit.

## Example Workflows

```text
/review
```
> Runs `diff_hygiene.py` to flag leftover debug logs, suppressions, conflict markers, or secret patterns, then fans out `code-reviewer` and `security-reviewer` in parallel and returns Blocking Issues, Non-Blocking Suggestions, and an `APPROVE` / `REQUEST CHANGES` verdict.

```text
/verify
```
> Detects runnable scripts from `package.json` / `pyproject.toml` / `Cargo.toml` / `Makefile`, executes them via `test-engineer`, checks real pass/fail/skip counts, and reports exact commands and exit codes.

```text
/security-audit supabase/migrations
```
> Audits RLS enablement, `SELECT`/`INSERT`/`UPDATE`/`DELETE` policies, `SECURITY DEFINER` functions, and auth boundaries via `security-reviewer`, explicitly separating confirmed vulnerabilities from hardening recommendations.

## Design Notes and Platform Scope

- **Workspace precedence:** Project-local rules (`AGENTS.md`, `GEMINI.md`, `.agents/rules/`) take higher priority than global plugins and remain the source of truth for project-specific conventions.
- **Zero per-tool-call hook overhead:** Only `SessionStart` is registered in `hooks.json` (runs once per session and fails open with `{}` on non-repo directories). `PreToolUse` hooks are intentionally omitted because Antigravity's `PreToolUse` contract requires an explicit decision (`allow`, `deny`, `ask`, or `force_ask`) with no passthrough option; native Antigravity sandbox and permission policies handle command gating cleanly without adding latency to every tool call.
- **Environment compatibility:** Uses only documented Antigravity plugin primitives (`plugin.json`, `hooks.json`, `rules/AGENTS.md`, `skills/*/SKILL.md`, `agents/*.md`) that work across Antigravity 2.0, Antigravity IDE, and Antigravity CLI (`agy`).

## Validation

Validate the plugin manifest, frontmatter, and structure with Antigravity's strict validator:

```bash
agy plugin validate . --strict
```

## License

MIT — see [LICENSE](./LICENSE).
