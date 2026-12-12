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

1. **Choose one scope, then inspect it:**
   - **Default (working tree):** Inspect `git status -sb`, `git diff --stat`, `git diff --cached --stat`, and `git ls-files --others --exclude-standard`. Review staged and unstaged changes as separate versions and inspect non-ignored new files. Do not use `git diff HEAD` as a substitute: an unstaged reversal can hide a staged change.
   - **Staged only:** Inspect `git diff --cached --stat` and the staged diff.
   - **Explicit base:** Inspect `<base>...HEAD`. Do not mix in working-tree changes unless separately requested.
   - Resolve the bundled [diff_hygiene.py](../autonomous-engineer/scripts/diff_hygiene.py) from the installed plugin or its checkout. Run the matching command (`<script>` is the resolved path; `<base>` is the requested revision):

     ```text
     python3 <script> . --worktree --json
     python3 <script> . --staged --json
     python3 <script> . --base <base> --json
     ```

   - Read `status`, `scopesChecked`, `findings`, `errors`, and `skipped`. Exit `2` or a `partial`/`error` result means coverage is incomplete. Review the missing scope separately when possible and disclose the gap regardless. Do not quote raw secret values.
   - The built-in scanner is a fast heuristic, not a security audit. If the project already configures an approved secret scanner, or an installed tool such as Gitleaks supports the requested scope, use it optionally with its documented redaction options. Check the installed tool's help, record the actual scope covered, and never install it or widen into repository history silently. If unavailable or unsuitable, report it as not run.

2. **Delegate parallel read-only specialist reviews (when subagents are available):**
   - Invoke `code-reviewer` and `security-reviewer` in parallel with self-contained briefs naming the exact workspace path, diff range, and focus areas.
   - If subagents are unavailable or the diff is tiny (<30 lines in 1 file), execute both review passes sequentially in the main session.

3. **Verify claims before reporting:**
   - Re-check each finding in its exact staged, unstaged, branch, or untracked version before reporting. Merge duplicate findings without losing which versions were checked.
   - Separate **Confirmed Issues** from **Theoretical / Hardening Suggestions**.

## Output Format

Deliver a concise, evidence-backed review containing:
- **Scope Reviewed:** Branch/commit range or working tree files reviewed.
- **Blocking Issues:** Must-fix correctness, regression, or confirmed security defects (exact file, line range, impact, minimal fix).
- **Diff Hygiene Check:** Scanner status, scopes, redacted findings, and incomplete or skipped coverage. Report any separate secret scanner result with its own scope.
- **Non-Blocking Suggestions:** Optional maintainability, test coverage, or hardening improvements.
- **Verdict:** `APPROVE`, `APPROVE WITH MINOR NOTES`, `REQUEST CHANGES`, or `INCOMPLETE` when a material scope could not be reviewed.