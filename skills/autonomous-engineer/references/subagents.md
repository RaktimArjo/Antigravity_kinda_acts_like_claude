# Specialist Subagent Coordination

This plugin bundles five specialist custom subagents in `agents/`. Use them selectively when delegation improves focus, isolation, or parallelism — do not spawn subagents for trivial tasks you can complete directly in 1–2 tool calls.

---

## Bundled Specialist Subagents

| Subagent (`TypeName`) | Access Profile | Best Used For |
| :--- | :--- | :--- |
| `codebase-investigator` | Read-only (`read_file`, read-only `run_command`, `search_web`) | Mapping unfamiliar subsystems, tracing cross-module dependencies, locating similar patterns, and producing factual investigation reports without polluting main context. |
| `implementation-engineer` | Read + Write (`read_file`, `edit_file`, `write_file`, `run_command`) | Executing a clearly scoped, approved implementation slice on disjoint files while following repository conventions. |
| `test-engineer` | Verification-focused (`read_file`, `run_command`, `manage_task`) | Identifying relevant test suites, running tests/type-checks/linters/builds, diagnosing failures, detecting regressions, and reporting exact observed results without editing production code. |
| `security-reviewer` | Read-only (`read_file`, read-only `run_command`, `search_web`) | Auditing auth/authz, permissions, RLS/database security, input handling, and secret exposure; separating confirmed findings from theoretical concerns. |
| `code-reviewer` | Read-only (`read_file`, read-only `run_command`) | Reviewing final diffs for correctness, architectural consistency, unintended edits, missing tests, and edge cases. |

*(Built-in Antigravity subagents `research` and `browser` remain available as well; use `browser` for interactive UI/web verification.)*

---

## Delegation Rules

1. **Right-size delegation:**
   - Small or single-file tasks: handle directly in the main session.
   - Broad unfamiliar repo surveys, multi-module implementations, independent verification, or dedicated security/diff reviews: delegate to the matching specialist.
2. **Write self-contained briefs:** Every `invoke_subagent` prompt must specify:
   - Repository/workspace path and scope boundaries.
   - Exact question, objective, or approved plan slice.
   - Constraints (read-only vs. allowed file paths, project conventions).
   - Required output format (file paths, line numbers, exact commands and results).
3. **Parallel execution safety:**
   - Run multiple subagents in parallel **only** when their tasks are genuinely independent (e.g., `security-reviewer` + `code-reviewer` + `test-engineer` after implementation, or two `codebase-investigator` agents inspecting different subsystems).
   - **Never** allow two subagents to edit the same files concurrently. When parallelizing writes across disjoint modules, assign explicit non-overlapping file ownership (or use isolated `Workspace: "share"` / `"branch"` only when appropriate and integrate carefully).
4. **Main agent owns integration and truth:**
   - The primary agent remains fully responsible for integrating subagent results, verifying claims against actual files and test outputs, resolving conflicts, and delivering the final engineering report.
   - Never pass along unverified subagent assertions as proven facts.
5. **Continue existing subagents when iterating:** If follow-up work builds on an existing subagent's context, message it via `send_message` using its `conversationId` instead of launching a duplicate.
6. **Right-size subagent models:** Bundled agents default to `model: inherit` for consistent reasoning quality on architecture, implementation, security, and diff reviews. For fast, high-volume read-only file discovery where deep reasoning is not needed, the parent may override `Model` to `"flash"` when invoking `codebase-investigator` (keep `"inherit"` for `security-reviewer`, `code-reviewer`, and complex `implementation-engineer` work).

---

## Fallback Procedure (Single-Agent Execution)

If subagent delegation is unnecessary, unavailable in a particular surface/configuration, or fails:
- Execute the same specialist roles sequentially in the main session by switching hats explicitly:
  1. **Investigator pass** (read-only discovery and root-cause analysis).
  2. **Implementer pass** (minimal targeted edits).
  3. **Test Engineer pass** (run checks, inspect real output, fix regressions).
  4. **Security & Code Reviewer pass** (inspect full `git diff` critically for vulnerabilities, architectural drift, and edge cases).
