---
name: review
description: >-
  Run a disciplined, read-only code and security review of uncommitted changes,
  staged diffs, or a branch diff using the code-reviewer and security-reviewer
  subagents plus automated diff-hygiene checks. Use when the user asks to
  review changes, inspect a diff, or check a branch before committing or
  opening a PR.
---

# Code & Diff Review (`/review`)

Perform a rigorous, strictly read-only review of the repository's current changes (uncommitted working tree, staged changes, or a specified base branch/commit range).

## Procedure

1. **Inspect scope & hygiene first:**
   - Run `git status -sb` and `git diff --stat` (plus `git diff --cached --stat` if staged changes exist, or `git diff <base>...HEAD --stat` if reviewing a branch).
   - Run the bundled diff-hygiene script [diff_hygiene.py](../autonomous-engineer/scripts/diff_hygiene.py) against the workspace to surface common accidents (conflict markers, debug logs, type/lint suppressions, secret patterns):
     ```bash
     python3 ~/.gemini/config/plugins/autonomous-engineer/skills/autonomous-engineer/scripts/diff_hygiene.py .
     ```
     *(If installed elsewhere, run `diff_hygiene.py` from this plugin's `skills/autonomous-engineer/scripts/` folder.)*

2. **Delegate parallel read-only specialist reviews (when subagents are available):**
   - Invoke `code-reviewer` and `security-reviewer` in parallel with self-contained briefs naming the exact workspace path, diff range, and focus areas.
   - If subagents are unavailable or the diff is tiny (<30 lines in 1 file), execute both review passes sequentially in the main session.

3. **Verify claims before reporting:**
   - Re-check every flagged file and line number against the actual diff so no false positives or hallucinated paths are reported.
   - Separate **Confirmed Issues** from **Theoretical / Hardening Suggestions**.

## Output Format

Deliver a concise, evidence-backed review containing:
- **Scope Reviewed:** Branch/commit range or working tree files reviewed.
- **Blocking Issues:** Must-fix correctness, regression, or confirmed security defects (exact file, line range, impact, minimal fix).
- **Diff Hygiene Check:** Output from `diff_hygiene.py` (stray logs, suppressions, conflict markers, secret patterns, unrelated churn).
- **Non-Blocking Suggestions:** Optional maintainability, test coverage, or hardening improvements.
- **Verdict:** `APPROVE`, `APPROVE WITH MINOR NOTES`, or `REQUEST CHANGES`.
