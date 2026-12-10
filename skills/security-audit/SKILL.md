---
name: security-audit
description: >-
  Run a strictly read-only application, authentication, authorization,
  database/RLS, SQL migration, input-validation, and secrets security audit
  using the security-reviewer subagent, separating confirmed vulnerabilities
  from hardening recommendations with explicit verification depth.
---

# Security & Database Audit (`/security-audit`)

Perform a thorough, strictly read-only security review following [security-and-database.md](../autonomous-engineer/references/security-and-database.md).

## Procedure

1. **Define scope:** Inspect repository layout, entry points, auth middleware, API routes, storage/bucket config, and database schema/migrations (`supabase/migrations/`, `prisma/`, `migrations/`, SQL files, etc.).
2. **Run audit (prefer `security-reviewer` subagent):**
   - Delegate to `security-reviewer` with the workspace path and target scope, or execute the read-only audit pass directly across:
     - **Authentication & session integrity**
     - **Object-level & function-level authorization (IDOR, tenant/role isolation, client-only checks)**
     - **Database & RLS policies** (`ENABLE ROW LEVEL SECURITY`, independent `SELECT`/`INSERT`/`UPDATE`/`DELETE` `USING`/`WITH CHECK` clauses, anonymous vs. authenticated access, `SECURITY DEFINER` `search_path` and `EXECUTE` grants, concurrency/race conditions)
     - **Input validation & injection** (SQLi, command injection, path traversal, SSRF, XSS, mass assignment)
     - **Secrets & sensitive data exposure** (hardcoded credentials, logs, client bundles, overly broad error responses)
3. **Apply the Verification Hierarchy honestly:**
   - Never claim security or RLS policies are runtime-verified from static file inspection alone. State explicitly which of the 4 levels were performed:
     1. Static code & SQL inspection
     2. Migration / syntax / lint validation
     3. Database execution
     4. Live role-based authorization testing

## Output Format

- **Verification Depth Performed:** Exact level(s) achieved and what requires live testing.
- **Confirmed Vulnerabilities:** Severity (`Critical`/`High`/`Medium`/`Low`), exact file and line range, exploit/failure mechanism, and minimal remediation.
- **Hardening Recommendations / Theoretical Risks:** Clearly separated from confirmed vulnerabilities.
- **Unverified Surfaces:** Systems, environments, or runtime policies not observable from source files.
- **Final Status:** `INVESTIGATION ONLY`
