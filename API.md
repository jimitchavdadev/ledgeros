# API Reference — LedgerOS

Base URL: `/api/v1`  
Authentication: `Authorization: Bearer <access_jwt>` (except `/health/`, `/auth/register/`, `/auth/login/`, `/auth/refresh/`).  
Errors: JSON `{"detail": "..."}` with standard HTTP status codes (`400`, `401`, `403`, `404`, `409`).

## Health
- `GET /health/` — Verifies API and database connectivity.

## Authentication & Team (`/auth/`)
- `POST /auth/register/` — Create organization + initial `ADMIN` user + seed standard Chart of Accounts. Returns `{access, refresh, user}`.
- `POST /auth/login/` — Authenticate with `{email, password}`. Returns `{access, refresh, user}`.
- `POST /auth/refresh/` — Refresh JWT access token.
- `GET /auth/me/` — Current authenticated user profile and organization.
- `GET / POST /auth/members/` — (`ADMIN`) List or add organization members.
- `PATCH /auth/members/{id}/` — (`ADMIN`) Update member `role` or `is_active` (protects last active admin).

## General Ledger (`/ledger/`)
- `GET / POST /ledger/accounts/` — List or create CoA accounts (`ADMIN`/`ACCOUNTANT`/`BOOKKEEPER` write; `AUDITOR` read-only).
- `GET / POST /ledger/periods/` — List or open fiscal periods.
- `POST /ledger/periods/{id}/close/` — (`ADMIN`/`ACCOUNTANT`) Close period after verifying zero drafts and balanced trial balance.
- `GET / POST /ledger/journals/` — List (paginated, filterable by `status`, `entry_date`) or create balanced `DRAFT` entry.
- `PUT / PATCH / DELETE /ledger/journals/{id}/` — Mutate or delete `DRAFT` entries only (`409` on posted/reversed).
- `POST /ledger/journals/{id}/post_entry/` — (`ADMIN`/`ACCOUNTANT`) Atomically post draft entry.
- `POST /ledger/journals/{id}/reverse/` — (`ADMIN`/`ACCOUNTANT`) Create and post linked reversing entry.
- `GET /ledger/statements/trial-balance/?as_of=YYYY-MM-DD&export=csv` — Trial balance JSON or CSV export.
- `GET /ledger/statements/income-statement/?start_date=&end_date=` — Revenue, Expenses, Net Income.
- `GET /ledger/statements/balance-sheet/?as_of=` — Assets, Liabilities, Equity, equation verification.
- `GET /ledger/summary/` — Dashboard KPI summary.

## Banking & Reconciliation (`/banking/`)
- `GET / POST /banking/batches/` — List batches or upload CSV (`file` multipart or `csv_content` JSON + `cash_account_id`). Triggers Celery auto-matching.
- `GET /banking/transactions/` — Paginated bank transactions with match suggestions.
- `GET /banking/transactions/{id}/candidates/` — Ranked candidate journal lines with confidence scores.
- `POST /banking/transactions/{id}/reconcile/` — (`ADMIN`/`ACCOUNTANT`) Confirm match with `{journal_line_id, note}`.
- `POST /banking/transactions/{id}/adjust/` — (`ADMIN`/`ACCOUNTANT`) Post adjusting entry against `{counter_account_id}` and reconcile.

## Audit Trail (`/audit/`)
- `GET /audit/events/` — Paginated immutable audit log (`action`, `entity_type` filters).
