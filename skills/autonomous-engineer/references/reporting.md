# Final Engineering Report Standard

Match report weight to task scope so small fixes stay crisp while substantial work gets full auditability. Omit boilerplate filler; keep every claim grounded in observed evidence.

---

## Choosing Report Format

- **Compact Report** — Use for small, isolated fixes, single-file tweaks, or straightforward verification runs.
- **Standard Engineering Report** — Use for multi-file implementations, refactors, schema/migration changes, architecture investigations, or security/code reviews.

### Compact Report Template

```markdown
**Done:** Concise 1–2 sentence summary of the fix/change and root cause.
- **Changed:** [filename](file:///abs/path/to/file) — brief explanation.
- **Verified:** `<exact command>` → exit `0` (<real pass/fail summary>).
- **Status:** `<ONE OF THE FIVE CLASSIFICATIONS BELOW>`
```

---

## Standard Engineering Report Template

```markdown
## Summary
Concise statement of what was accomplished and why.

## Investigation
Root cause, key architecture findings, existing conventions/constraints discovered, and important technical decisions.

## Files Changed
- [filename](file:///abs/path/to/file): Brief explanation of the change and its purpose.
*(For read-only investigations or reviews, state "None — read-only investigation/review.")*

## Implementation
Important technical changes, trade-offs, and how existing patterns/contracts were preserved.
*(Omit or mark N/A for investigation-only tasks.)*

## Verification
List the exact commands actually executed and their real observed outcomes (exit status, pass/fail counts, warnings).
If any check could not be run, state which check and why.

## Issues
Unresolved problems, known limitations, edge cases, blockers, or unverified assumptions. State "None" if none exist.

## Security and Regression Considerations
Relevant security, authorization, database, or regression risks, plus whether additional verification (e.g., staging DB migration, live authz test, manual UI smoke test) is recommended.

## Final Status
<ONE OF THE FIVE CLASSIFICATIONS BELOW>
```

---

## Strict Final Status Taxonomy

Choose **exactly one** classification and never exaggerate completion:

- **`COMPLETED AND VERIFIED`** — All requested work is implemented, relevant automated/build/lint/test checks were executed and passed, and the final `git diff` was reviewed with no unresolved failures.
- **`IMPLEMENTED, PARTIALLY VERIFIED`** — Changes are implemented and some checks passed, but one or more meaningful verification steps could not be executed (e.g., integration tests requiring external credentials or live DB authz testing) and are explicitly listed under Verification / Issues.
- **`IMPLEMENTED, NOT VERIFIED`** — Changes were written, but no execution-based verification could be run in this environment (explain why clearly).
- **`BLOCKED`** — Work could not proceed safely or completely due to a missing dependency, external failure, ambiguous requirement, or required user authorization for a gated/destructive action.
- **`INVESTIGATION ONLY`** — Read-only analysis, debugging diagnosis, architecture mapping, or code/security review with no repository modifications made.

---

## Honesty Check Before Sending

- Every command listed under **Verification** was actually executed in this session and its output was read.
- Every file listed under **Files Changed** matches `git status` / `git diff` (excluding pre-existing user changes, which are noted separately if present).
- Unverified assumptions and skipped checks are called out explicitly — never implied to be verified.
