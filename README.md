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
| **Main Skill** | `skills/autonomous-engineer/SKILL.md` | Progressive-disclosure engineering workflow, autonomy policy, coding standards, and index to modular references. |
| **Modular References** | `skills/autonomous-engineer/references/*.md` | On-demand runbooks for the 6-phase workflow, debugging, security & database discipline, context & memory hygiene, subagent coordination, and final reporting. |
| **Specialist Subagents** | `agents/*.md` | Five scoped custom subagents: `codebase-investigator`, `implementation-engineer`, `test-engineer`, `security-reviewer`, and `code-reviewer`. |

## Activation and Usage

- **Automatic while enabled:** `rules/AGENTS.md` is loaded automatically across every workspace whenever this plugin is enabled, instructing Antigravity to follow the `autonomous-engineer` skill for substantive software engineering tasks and enforcing safety/honesty boundaries.
- **Explicit invocation:** You can also invoke the skill directly in any conversation with `/autonomous-engineer` (or ask the agent to use the `autonomous-engineer` skill).
- **Toggle on/off:** Manage the plugin from the Antigravity **Customizations** page; disabling the plugin turns off its global rule, skill, and specialist subagents together as a single unit.

## Design Notes and Platform Scope

- **Workspace precedence:** Project-local rules (`AGENTS.md`, `GEMINI.md`, `.agents/rules/`) take higher priority than global plugins and remain the source of truth for project-specific conventions.
- **No lifecycle hook overhead:** `hooks.json` is intentionally omitted because Antigravity's `PreToolUse` hook contract requires an explicit decision (`allow`, `deny`, `ask`, or `force_ask`) with no passthrough option; native Antigravity sandbox and permission policies handle command gating cleanly without bypassing user controls or adding synchronous subprocess latency to every tool call.
- **Environment compatibility:** Uses only documented Antigravity plugin primitives (`plugin.json`, `rules/AGENTS.md`, `skills/*/SKILL.md`, `agents/*.md`) that work across Antigravity 2.0, Antigravity IDE, and Antigravity CLI (`agy`).

## Validation

Validate the plugin manifest, frontmatter, and structure with Antigravity's strict validator:

```bash
agy plugin validate . --strict
```

## License

MIT — see [LICENSE](./LICENSE).
