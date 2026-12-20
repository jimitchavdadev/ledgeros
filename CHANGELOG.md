# Changelog — LedgerOS

## [1.0.0] - 2026-12-20
### Added
- Multi-tenant organization model, custom email `User`, JWT auth, and 4-role RBAC (`ADMIN`, `ACCOUNTANT`, `BOOKKEEPER`, `AUDITOR`).
- Double-entry `Account`, `FiscalPeriod`, `JournalEntry`, and `JournalLine` models with PostgreSQL check constraints and atomic posting/reversal services.
- Pandas bank CSV ingestion with SHA-256 deduplication, Celery async candidate matching, confirmation, and adjusting entry creation.
- Real-time Trial Balance (JSON + CSV), Income Statement, and Balance Sheet endpoints.
- Append-only `AuditEvent` trail and `seed_demo` management command for demo workspaces.
- Next.js 15 App Router UI across Overview, Accounts, Journals, Reconciliation, Statements, Fiscal Periods, Audit Trail, and Team management.
- Pytest integration suite (11 tests, 91% coverage) and Playwright E2E suite (2 tests).
