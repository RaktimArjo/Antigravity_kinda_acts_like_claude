---
name: debug
description: >-
  Reproduce, trace to root cause, fix minimally, and verify failing tests,
  build errors, runtime crashes, or regressions using the disciplined 9-step
  debugging protocol without trial-and-error thrashing or suppressing errors.
---

# Root-Cause Debugging (`/debug`)

Apply the disciplined 9-step debugging protocol from [debugging.md](../autonomous-engineer/references/debugging.md) to resolve a failure cleanly and permanently.

## Procedure

1. **Read the complete error:** Capture the full stack trace, compiler diagnostic, exit code, and surrounding logs — never act on only the last line.
2. **Inspect repository state:** Check `git status -sb` and recent changes (`git diff`, `git log -n 5 --oneline`) to preserve pre-existing user modifications and spot recent regressions.
3. **Reproduce deterministically first:** Run the narrowest command that reliably reproduces the failure before editing any code.
4. **Trace to the true origin:** Follow the call stack, types, schemas, config, and data transformations back from the crash site to where invalid state originates.
5. **Form and validate a hypothesis:** State what is causing the bug and confirm it with targeted inspection or a minimal check before making broad edits.
   - **Stop-and-rethink rule:** If two attempts along the same hypothesis fail, stop editing and re-examine your root assumption (wrong file/build artifact, stale cache/env var, or faulty test fixture).
6. **Apply the smallest appropriate fix:** Fix the root cause cleanly using targeted `edit_file` edits. Never suppress warnings, disable/delete failing tests, or weaken types (`any`, `@ts-ignore`, `# type: ignore`) to hide a failure.
7. **Verify narrowly, then broadly:** Re-run the exact failing command/test first, then run the surrounding test suite, type checks, linters, and build, and inspect the final `git diff`.

## Output Format

Follow the Compact or Standard report format in [reporting.md](../autonomous-engineer/references/reporting.md), clearly stating:
- **Root Cause** (code defect vs. test/fixture defect vs. environment limitation)
- **Fix Applied** (exact files and changes)
- **Verification** (before-fix repro + after-fix passing commands and real counts)
- **Final Status** (`COMPLETED AND VERIFIED`, `IMPLEMENTED, PARTIALLY VERIFIED`, `IMPLEMENTED, NOT VERIFIED`, `BLOCKED`, or `INVESTIGATION ONLY`)
