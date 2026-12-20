# System Design — LedgerOS

## Architecture Overview

LedgerOS follows a decoupled client-server architecture with asynchronous background processing:

```
Next.js 15 Frontend (:3101)
   │  REST + JWT Bearer
   ▼
Django 5.1 / DRF API (:8101) ───────► PostgreSQL 16 (Ledger, Accounts, Banking, Audit)
   │
   └── Celery Task Queue ──► Redis 7 (:6381) ──► Celery Worker (Auto-Matching)
```

## Module Boundaries

### Backend (`backend/apps/`)
- `accounts`: Custom email-based `User`, `Organization`, `RoleChoices` (`ADMIN`, `ACCOUNTANT`, `BOOKKEEPER`, `AUDITOR`), JWT issuance, and DRF permission classes (`HasOrganization`, `CanDraftOrViewLedger`, `CanPostOrReconcile`, `IsOrgAdmin`).
- `ledger`: `Account`, `FiscalPeriod`, `JournalEntry`, `JournalLine`, `services/posting.py` (atomic posting & reversals), `services/periods.py` (period close invariants), `services/statements.py` (SQL aggregation + Pandas Trial Balance, P&L, Balance Sheet).
- `banking`: `BankImportBatch`, `BankTransaction`, `ReconciliationMatch`, `services/csv_parser.py` (Pandas validation & SHA-256 deduplication), `services/matcher.py` (amount/date/reference/token scoring), `tasks.py` (Celery task with exponential retry).
- `audit`: Append-only `AuditEvent` store and `record_audit_event()` helper invoked inside atomic write transactions.

### Frontend (`frontend/src/`)
- `lib/api.ts` & `lib/auth.tsx`: Typed fetch client, JWT localStorage session management, and React AuthContext.
- `components/AppShell.tsx`: Responsive navigation rail with RBAC visibility, skip link, demo dataset banner, and accessible landmark layout.
- Route views: Overview (`/`), Chart of Accounts (`/accounts`), Journal Ledger (`/journals`), Reconciliation (`/reconciliation`), Statements (`/statements`), Fiscal Periods (`/periods`), Audit Trail (`/audit`), Team & Roles (`/team`).

## Key Invariants

1. **Zero-Sum Double Entry**: Enforced on draft creation/update, re-verified under `select_for_update()` on posting, and guarded at PostgreSQL row level via `jl_non_negative` and `jl_exactly_one_side`.
2. **Immutability**: `POSTED` and `REVERSED` journal entries reject `PUT`/`PATCH`/`DELETE` (`409 Conflict`). Corrections create a linked reversing entry.
3. **Period Locking**: Posting, editing, or reversing into a `CLOSED` `FiscalPeriod` date range is rejected.
4. **Idempotent Bank Imports**: SHA-256 fingerprints per `(cash_account, date, description, amount, occurrence_index)` prevent duplicate transactions across re-uploads.
