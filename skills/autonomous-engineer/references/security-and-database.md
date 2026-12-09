# Security and Database Engineering Discipline

Read this reference whenever a task touches authentication, authorization, permissions, secrets, input validation, cryptography, file/storage access, APIs, databases, migrations, or security audits.

---

## Application Security Checklist

When implementing or reviewing code:
- **Authentication & session handling:** Verify identity checks cannot be bypassed, tokens/sessions are validated server-side, and expiration/revocation are enforced.
- **Authorization (Authz):** Verify object-level and function-level authorization on every sensitive endpoint or action — never rely on client-side checks or hidden UI.
- **Input validation & injection:** Validate untrusted input at system boundaries; enforce parameterized queries (no string-interpolated SQL), safe shell argument handling (no unsanitized shell interpolation), path traversal guards, and XSS/CSRF/SSRF protections.
- **Secrets & credentials:** Confirm secrets are never hardcoded, logged, committed, or leaked in error responses or client bundles.
- **Error handling & information disclosure:** Avoid leaking stack traces, internal SQL errors, or sensitive tokens to unauthenticated callers.
- **Confirmed vs. theoretical findings:** In security reviews, explicitly separate **confirmed vulnerabilities** (with exact file, line, and exploit path) from **hardening recommendations / theoretical risks**.

---

## Database and Backend Discipline

Before changing or reviewing database schemas, migrations, or data-access layers:
1. **Inspect the complete relevant schema** — tables, columns, nullability, defaults, foreign keys, indexes, check constraints, triggers, views, and extensions.
2. **Review existing migrations** — check ordering, idempotency, naming conventions, and whether rollback/down migrations are used.
3. **Trace relationships and constraints** — check cascade behaviors (`ON DELETE CASCADE` / `RESTRICT`), uniqueness constraints, and backward compatibility with running application code during rolling deploys.
4. **Audit authentication and authorization layers** — inspect application middleware AND database-level policies together.
5. **Review Row-Level Security (RLS)** (PostgreSQL, Supabase, etc.):
   - Verify RLS is actually enabled (`ENABLE ROW LEVEL SECURITY`) on sensitive tables.
   - Evaluate `SELECT`, `INSERT`, `UPDATE`, and `DELETE` policies (`USING` and `WITH CHECK`) independently.
   - Check anonymous (`anon` / unauthenticated) and authenticated (`authenticated` / tenant / role) access paths separately.
   - Verify policies cannot be bypassed through joins, views, or overly broad service roles.
6. **Inspect database functions and privileges:**
   - Check `SECURITY DEFINER` functions carefully: verify fixed `search_path`, strict parameter validation, explicit authorization checks inside the function, and restricted `EXECUTE` grants (revoke from `PUBLIC`/`anon` when inappropriate).
   - Check schema/table/sequence grants and default privileges.
7. **Review storage and bucket permissions:** Inspect object-level read/write/list/delete rules, signed URL lifetimes, content-type/size validation, and path scoping.
8. **Evaluate concurrency and transactions:** Check isolation assumptions, race conditions (check-then-act without locks or unique constraints), deadlocks, and long-running migration locks on large tables.

---

## Strict Verification Hierarchy (Honesty Rule)

Never claim database security or migration correctness is "verified" solely because SQL or policy files look right. Explicitly report which level(s) were actually performed:

1. **Static code & SQL inspection** — Reviewed schema, migrations, policies, and queries in source files only.
2. **Migration / syntax / lint validation** — Parsed or validated SQL/schema with local tooling (e.g., schema validator, SQL linter, ORM check).
3. **Database execution** — Applied migrations and ran queries against a real local/staging database engine.
4. **Live authorization testing** — Executed negative and positive access tests as distinct roles (unauthenticated/anonymous, unauthorized user/tenant, authorized user, admin) and observed actual allow/deny outcomes.

---

## Destructive Operation Gate

**Always stop and obtain explicit user authorization** before executing any destructive database operation (`DROP`, `TRUNCATE`, irreversible `DELETE`, destructive schema alteration on shared/staging/production databases, or running migrations against non-local environments).
