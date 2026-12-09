# Debugging Intelligence

Apply this disciplined protocol whenever a test, build, migration, script, or runtime behavior fails.

---

## 9-Step Debugging Loop

1. **Read the complete relevant error.** Inspect the full stack trace, compiler diagnostic, exit code, and surrounding log lines — never act on only the last line.
2. **Identify the failing component.** Determine whether the failure is in application code, test setup, build tooling, dependency version, configuration, or environment/sandbox constraints.
3. **Reproduce deterministically.** Run the narrowest command that reproduces the failure reliably (e.g., a single test case or minimal repro script) before editing code.
4. **Trace to the origin.** Follow the call stack, data transformations, and state transitions back from the crash or assertion site to where invalid state or wrong behavior actually originates.
5. **Inspect related code and dependencies.** Check callers, schemas, types, mocks, fixtures, and recent changes (`git diff`, `git log -n 5`) around the origin.
6. **Form a testable hypothesis.** State clearly what you believe is causing the failure and what observable change will prove or disprove it.
7. **Validate the hypothesis.** Confirm with targeted inspection, logging, or a minimal test before making broad edits.
8. **Apply the smallest appropriate fix.** Fix the root cause cleanly without speculative collateral changes.
9. **Verify narrowly, then broadly.** Re-run the exact failing test first, then run the related module suite, type checks, linters, and broader regression tests.

---

## Anti-Patterns (Strictly Forbidden)

- **No random trial-and-error.** Never apply speculative edits hoping an error disappears.
- **No hiding failures.** Never suppress warnings, disable or delete failing tests, weaken type definitions (`any`, `@ts-ignore`, `# type: ignore`), skip linters, or remove input validation unless the user explicitly approves a justified exception.
- **No infinite loops on a broken assumption.** If two attempts along the same hypothesis fail, stop editing and re-examine your root assumption from first principles:
  - Am I looking at the right file / built artifact / runtime environment?
  - Is a cache, stale build, fixture, or environment variable masking the real state?
  - Is the test expectation or specification itself inconsistent with the codebase?

---

## Diagnosing Environment vs. Code Failures

Distinguish clearly in your diagnosis and final report:
- **Code defect:** Caused by implementation logic, types, or contracts (fix and verify).
- **Test/fixture defect:** Broken mock, stale snapshot, or flawed test setup (verify against intended behavior before updating tests).
- **Environment/sandbox limitation:** Missing binary, unavailable network, missing database/service, or missing credentials (do not fabricate workarounds that bypass security or fake passing checks; report clearly as a blocker or unverified item).
