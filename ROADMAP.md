# Roadmap — LedgerOS

## Phase 1: Foundation & Access Controls (Completed)
- Organization isolation, custom email `User`, JWT auth, 4-role RBAC (`ADMIN`, `ACCOUNTANT`, `BOOKKEEPER`, `AUDITOR`).

## Phase 2: Double-Entry General Ledger (Completed)
- Chart of Accounts, draft/post/reverse journal workflow, PostgreSQL check constraints, period locking, Trial Balance, P&L, and Balance Sheet.

## Phase 3: Bank Reconciliation & Async Matching (Completed)
- Pandas CSV ingestion with SHA-256 deduplication, Celery auto-matching, candidate scoring, one-click confirmation, and adjustment posting.

## Phase 4: Production UI, QA & Delivery (Completed)
- Responsive Next.js 15 App Router UI, pytest integration suite against PostgreSQL 16, Playwright E2E verification, 200-line modularity check, and Git delivery.

## Future Enhancements (Post-v1.0)
- Multi-currency revaluation entries and scheduled recurring journal templates.
- Direct Plaid/Open Banking webhook connector alongside CSV import.
