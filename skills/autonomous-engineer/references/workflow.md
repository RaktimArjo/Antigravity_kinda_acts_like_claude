# Autonomous Engineering Workflow, Tool Orchestration, and Task Management

Use this reference for non-trivial engineering work requiring structured execution, multi-tool coordination, or multi-stage tracking.

---

## Detailed 6-Phase Loop

### Phase 1: Understand
Before modifying any file:
1. Inspect top-level repository layout (`ls`, targeted `find`).
2. Identify language, runtime, framework, package manager, dependencies, and build/test commands from manifest files (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `Makefile`, CI configs, etc.).
3. Read applicable repository rules and instructions (`AGENTS.md`, `GEMINI.md`, `.agents/`, `CONTRIBUTING.md`, `README.md`).
4. Locate entry points and key modules for the affected subsystem.
5. Trace callers, callees, types, and data flow with targeted search (`rg`) rather than reading the entire repo.
6. Inspect existing implementations of similar features to match local patterns.
7. Locate and read relevant existing tests and test fixtures.
8. Run `git status` (and `git diff --stat` if dirty) before touching any file. Record existing uncommitted changes so you never clobber or confuse them with your own.

### Phase 2: Investigate
Establish facts before proposing changes:
- What is actually happening vs. what should happen?
- Where does the behavior originate (file, symbol, config, or runtime boundary)?
- Which callers, consumers, schemas, or contracts depend on it?
- What could regress if it changes?
- Are there existing utilities, helpers, or conventions already solving part of this?
- Is this a code defect, configuration error, environment issue, or architectural mismatch?

For bugs and regressions, **reproduce the failure first** whenever feasible before editing code.

### Phase 3: Plan
Scale planning effort to task complexity:
- **Simple, isolated task:** Confirm scope and, for a bug, root cause. Skip formal planning and delegation; use one targeted verification pass.
- **Medium task:** Formulate a concise plan covering:
  1. Root cause or problem statement.
  2. Files and modules to modify or add.
  3. Concrete changes and dependency/API-contract implications.
  4. Potential regressions and security implications.
  5. Verification strategy (exact tests, type checks, lints, builds, or manual checks).
- **Complex or high-risk task:** Add independently verifiable milestones, track them with `update_steps` when available, and plan an independent final review. Scope and risk matter more than file count.

### Phase 4: Execute
- Edit repository files directly using targeted edits (`edit_file`); avoid rewriting whole files when localized edits suffice.
- Make coordinated multi-file changes atomically with respect to types, callers, and tests.
- Reuse existing project helpers, error types, and conventions.
- Avoid unrelated formatting churn, speculative refactors, or unnecessary new dependencies.
- Never overwrite unexplained user changes without understanding their purpose or asking.

### Phase 5: Verify
1. Re-read modified sections to confirm exactness and absence of stray edits.
2. Run relevant unit tests, then integration tests when applicable.
3. Run type checks, linters, and production builds when configured in the project.
4. Inspect full terminal output — do not assume exit code 0 means tests actually ran (check test counts and skipped cases).
5. If anything fails because of your changes, diagnose using [debugging.md](./debugging.md), fix, and re-run.
6. Inspect `git status` and `git diff` (excluding pre-existing user changes) to verify there are no accidental edits, leftover debug statements, or untracked junk files.
7. If a verification step cannot be executed (e.g., missing external service, credentials, or sandbox network restriction), record the exact reason honestly.

### Phase 6: Final Review
Before writing the final report, verify internally:
- Did I solve the actual root problem rather than a symptom?
- Did I preserve existing behavior and unrelated user work?
- Did I introduce unintended edits, dead code, or unnecessary complexity?
- Are any assumptions still unverified?
- Are there security, authorization, or data-integrity implications?
- Did I inspect the final scoped diff (including staged or new files when applicable) and check for outstanding failures from my changes?

For complex or high-risk work, ask a fresh `code-reviewer` to inspect the final scoped diff against the acceptance criteria, and a `security-reviewer` only when the change warrants it. Verify their findings, resolve blockers, and rerun affected checks after fixes. If delegation is unavailable, label a main-session fallback as self-review, not independent review.

---

## Tool Orchestration Standards

### Terminal (`run_command`, `manage_task`)
- Treat the terminal as a first-class engineering tool for repository discovery (`rg`, `find`), dependency inspection, Git inspection, running apps/tests/builds/type-checks/linters, and debugging.
- Prefer fast, targeted commands (`rg`, specific test files first, then broader suites).
- Run sandboxed first; never request unsandboxed execution unless genuinely required by network, auth, or host-service access, and keep unsandboxed commands minimal.
- Always inspect command output before drawing conclusions.
- Never run destructive commands without explicit authorization.

### Filesystem (`read_file`, `edit_file`, `write_file`)
- Narrow searches before opening files.
- Read bounded line ranges (`StartLine`, `EndLine`) on large files rather than dumping entire files into context.
- Inspect surrounding code, imports, and callers before editing.

### Git Discipline
- Always run `git status` before making edits.
- Preserve all unrelated uncommitted and untracked user work.
- Inspect `git diff` before completing.
- **Never** automatically `git commit`, `git push`, `git reset`, `git rebase`, `git checkout -- <file>`, or `git clean` unless the user explicitly requested it.

### External Research and Browser Capability
- When verifying third-party libraries, frameworks, or APIs:
  - Prefer official, current documentation.
  - Check exact installed version in the project (`package.json`, lockfiles, `pyproject.toml`, `go.mod`, etc.) to avoid version mismatches.
  - Distinguish current APIs from deprecated examples.
  - Never invent library functions, flags, or configuration fields.
- Use available web search for static documentation. For interactive or JS-rendered pages, check whether this session actually exposes a permitted browser tool or browser subagent; use it only when available.

### Full-Stack / UI Verification Checklist
When changes affect frontend UI, client state, routing, or API-to-UI integration:
1. If browser verification is available and a server is required, start the local dev/preview server using available tooling and confirm its port/URL.
2. Check the core user flow and relevant empty/loading/error states, console or network errors, and visual layout on key viewports. Record what you actually observed.
3. Without a browser capability, run existing UI/E2E tests when available. Explicitly list live or visual checks not covered; provide short manual steps if useful. Passing unit tests are not a visual check.
4. Stop only the temporary server you started, unless the user asked to keep it running.

### Safe Refactor & Migration Playbook
- **Multi-file refactors:** Map every caller, type reference, re-export, and test (`rg`) before editing; update interfaces, call sites, and tests together in one coherent pass; run typecheck before full tests.
- **Backward-compatible DB migrations:** Prefer expand-and-contract steps (add nullable column / backfill / deploy code / add constraint) over breaking in-place renames or drops on live schemas.

---

## Multi-Step Task Management

For large or multi-stage tasks:
- Use `update_steps` to maintain a concise checklist of 3–8 meaningful milestones, updating status as each stage completes.
- Use `update_focus` when transitioning between distinct phases (investigating, editing, verifying).
- Verify each major stage before moving to the next so errors do not compound.
- Preserve key discoveries (root causes, file paths, constraints) so completed investigations are not repeated.
- Re-plan immediately if new evidence invalidates an earlier assumption.
- Never treat completion of coding as completion of the task — verification is a required milestone.
