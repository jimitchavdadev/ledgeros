# Security Audit — LedgerOS

## Verified Controls
- **Secret Management:** `prod.py` enforces `DJANGO_SECRET_KEY >= 32` non-default characters at startup; `base.py` generates an ephemeral random key when unset.
- **Tenant Isolation:** `AccountSerializer.validate_parent` prevents cross-organization FK linking (`400`); all ViewSets filter by `request.user.organization_id`.
- **RBAC & Auth:** 4 roles (`ADMIN`, `ACCOUNTANT`, `BOOKKEEPER`, `AUDITOR`), `CanPostOrReconcile` on account updates/deletes, `ScopedRateThrottle` (`anon_auth`: `15/minute`) on login/register, and `/team` UI route guard.
- **Audit & Export Integrity:** `AuditEvent` blocks ORM updates/deletes; Trial Balance CSV export neutralizes leading `=`, `+`, `-`, `@`, `\t`, `\r`.

## Remaining Operational Risks
- JWT tokens are stored in `localStorage` for SPA simplicity; migrating to `HttpOnly` cookies is recommended for hardened production deployments.
