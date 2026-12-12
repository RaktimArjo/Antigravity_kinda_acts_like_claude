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
| **SessionStart Hook** | `hooks.json`, `hooks/session-start.py` | Runs once at conversation startup to inject bounded Git, stack/script, CI, migration, and local-rule snapshots for up to four workspace roots. |
| **Specialist Subagents** | `agents/*.md` | Five scoped custom subagents: `codebase-investigator`, `implementation-engineer`, `test-engineer`, `security-reviewer`, and `code-reviewer`. |

## Activation and Usage

- **Automatic while enabled:** `rules/AGENTS.md` is loaded automatically across every workspace whenever this plugin is enabled, and the `SessionStart` hook preloads a compact repo snapshot at the start of each session.
- **Slash-command invocation:**
  - `/autonomous-engineer` — Full 6-phase engineering workflow for features, refactors, and investigations.
  - `/review` — Scans staged, unstaged and non-ignored untracked changes by default, or the focused staged/branch scope when requested, plus specialist review where available.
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
- **Zero per-tool-call hook overhead:** Only `SessionStart` is registered in `hooks.json` (runs once per session; skips roots with no project signal and reports unavailable Git status as unknown). `PreToolUse` hooks are intentionally omitted because Antigravity's `PreToolUse` contract requires an explicit decision (`allow`, `deny`, `ask`, or `force_ask`) with no passthrough option; native Antigravity sandbox and permission policies handle command gating cleanly without adding latency to every tool call.
- **Environment compatibility:** Uses only documented Antigravity plugin primitives (`plugin.json`, `hooks.json`, `rules/AGENTS.md`, `skills/*/SKILL.md`, `agents/*.md`) that work across Antigravity 2.0, Antigravity IDE, and Antigravity CLI (`agy`).

## Helper behavior

`diff_hygiene.py` is a heuristic, not a security scanner. From the plugin checkout:

```bash
python3 skills/autonomous-engineer/scripts/diff_hygiene.py . --worktree --json
python3 skills/autonomous-engineer/scripts/diff_hygiene.py . --staged --json
python3 skills/autonomous-engineer/scripts/diff_hygiene.py . --base main --json
```

With no scope flag the CLI keeps its original unstaged-only behavior. The three flags are mutually exclusive. The scanner inspects added text from Git patches and non-ignored untracked UTF-8 regular files (up to 250 files and 1 MiB per file). It does not scan tracked binary contents, submodule contents, ignored files, or history outside the requested diff. JSON reports `status`, `scopesChecked`, `findings`, `errors`, and `skipped`; findings include scope and location, not matched values. Exit `0` means the scan completed, not that findings are absent; `--strict` returns `1` for high-severity findings, and exit `2` means incomplete coverage or an error. Review may use an already available, properly redacted secret scanner separately.

Live browser verification is capability-dependent. If unavailable, the plugin uses existing UI/E2E checks when possible and reports what still needs a live or visual check.

## Validation

Validate the plugin manifest, frontmatter, and structure with Antigravity's strict validator:

```bash
agy plugin validate . --strict
python3 -m unittest discover -s tests -v
```

The validator checks loader compatibility, not live hook or agent behavior. See the [evaluation harness](./benchmarks/README.md) for comparing agent behavior across plugin versions.

## License

MIT — see [LICENSE](./LICENSE).
