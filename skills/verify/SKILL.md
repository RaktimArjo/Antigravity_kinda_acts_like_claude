---
name: verify
description: >-
  Discover and run the repository's real unit/integration tests, type checks,
  linters, and builds via the test-engineer subagent, inspect actual output and
  test counts, diagnose failures, and report an honest verification verdict
  without editing production code.
---

# Verification Runner (`/verify`)

Independently verify the current workspace state by executing real project checks and reporting observed results honestly.

## Procedure

1. **Discover checks:**
   - Inspect `git status -sb`, `git diff --stat`, and project manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`, CI workflows) — or run [repo_snapshot.py](../autonomous-engineer/scripts/repo_snapshot.py) — to identify all applicable checks (unit tests, integration tests, type checks, linters, builds).

2. **Execute verification (prefer `test-engineer` subagent):**
   - Delegate to `test-engineer` with the workspace path, changed files, and discovered check commands, or execute the checks directly in the main session while keeping production source files untouched.
   - Run targeted checks for modified areas first, then broader regression/typecheck/lint/build checks as practical.
   - Inspect full stdout/stderr and exit codes — never assume exit code `0` means non-empty tests executed (verify pass/fail/skip counts).
   - For UI changes, use an available browser capability for live checks and existing UI/E2E tests when configured. If live interaction or visual validation is unavailable, report the exact gap; do not infer it from passing unit tests.

3. **Diagnose failures & gaps:**
   - For every failing check, capture the exact error/stack trace, identify whether it is a code defect, test/fixture issue, or environment/sandbox limitation, and cite exact file paths and line numbers.
   - List any checks that could not run (e.g., missing credentials, live DB, network-gated tests) explicitly.

## Output Format

- **Commands Executed & Outcomes:** Table with exact command, exit code, and observed pass/fail/skip counts or key errors.
- **Failure Diagnoses:** Root-cause analysis for each failure (or `None`).
- **Unverified Surfaces / Skipped Checks:** Anything not executed and why.
- **Verification Verdict:** `VERIFIED`, `PARTIALLY VERIFIED`, `FAILED`, or `UNVERIFIED`.
