# LedgerOS — Financial Operations & Double-Entry Ledger Platform

LedgerOS is a full-stack financial operations platform providing auditable double-entry bookkeeping, organization-scoped chart of accounts, bank CSV reconciliation, formal fiscal period close, live financial statements, and least-privilege RBAC.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=next.js&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)

---

## Table of Contents

1. [Problem Statement & Value Proposition](#1-problem-statement--value-proposition)
2. [Key Capabilities](#2-key-capabilities)
3. [Application Screenshots & Visual Verification](#3-application-screenshots--visual-verification)
4. [Technology Stack](#4-technology-stack)
5. [System Architecture](#5-system-architecture)
6. [Major Workflows](#6-major-workflows)
7. [Database & Data Model](#7-database--data-model)
8. [API Overview](#8-api-overview)
9. [Authentication & Security](#9-authentication--security)
10. [Project Directory Structure](#10-project-directory-structure)
11. [Local Setup & Running the Application](#11-local-setup--running-the-application)
12. [Automated Testing & Verification Results](#12-automated-testing--verification-results)
13. [Deployment Notes](#13-deployment-notes)
14. [Limitations & Known Issues](#14-limitations--known-issues)
15. [Development Roadmap](#15-development-roadmap)
16. [Documentation Index](#16-documentation-index)
17. [Contributing](#17-contributing)

---

## 1. Problem Statement & Value Proposition

Small organizations outgrowing spreadsheets need strict accounting invariants—balanced debits/credits, immutable posted entries, period-close locks, and bank-to-ledger reconciliation—without enterprise ERP overhead.

LedgerOS enforces:
- **Double-entry invariants** in DRF serializers, atomic Django `transaction.atomic()` services, and PostgreSQL `CheckConstraint`s (`jl_non_negative`, `jl_exactly_one_side`).
- **Atomic reversal un-reconciliation** (`reversal.py`) so reversing a matched cash entry cleanly unlinks `ReconciliationMatch` and returns `BankTransaction` to `UNMATCHED`.
- **Non-overlapping fiscal periods** and closed-period posting locks.
- **Exact `Decimal` financial statements** (`Trial Balance`, `Income Statement`, `Balance Sheet`) with formula-safe CSV export.

---

## 2. Key Capabilities

| Capability | Implementation Summary |
|---|---|
| **Double-Entry General Ledger** | `DRAFT` CRUD (`PATCH` partial updates), `select_for_update()` entry numbering, atomic `post_entry`, and linked `reverse` with automatic bank un-reconciliation. |
| **Chart of Accounts** | Multi-tenant `Account` hierarchy with org-scoped `parent` FK validation, `normal_balance` consistency, and immutability once journal/bank activity exists. |
| **Bank CSV Reconciliation** | Multipart file + inline CSV import (`csv_parser.py`) with SHA-256 deduplication, Celery/Redis candidate scoring, match confirmation, and one-click adjustment entries. |
| **Fiscal Period Close** | Validates zero draft entries and balanced trial balance before locking (`CLOSED`); blocks overlapping period ranges. |
| **Financial Statements & KPIs** | Exact `Decimal` Trial Balance (with formula-safe CSV export), P&L, Balance Sheet (`Assets = Liabilities + Equity`), and `is_cash_account`-backed cash KPI. |
| **RBAC & Immutable Audit Trail** | Four roles (`ADMIN`, `ACCOUNTANT`, `BOOKKEEPER`, `AUDITOR`), `anon_auth` login/register throttling, `/team` UI guard, and ORM-immutable `AuditEvent` logging. |

---

## 3. Application Screenshots & Visual Verification

All screenshots below were captured from the live application running against PostgreSQL 16, Redis 7, Django/Gunicorn (`config.settings.prod`), and Next.js 15.

### Sign-In Screen (`docs/assets/screenshots/login.png`)
![LedgerOS Sign-In](docs/assets/screenshots/login.png)

### Financial Overview & Balance Sheet Verification (`docs/assets/screenshots/dashboard.png`)
![LedgerOS Dashboard](docs/assets/screenshots/dashboard.png)

### Journal Ledger — Posted Double-Entry Transaction (`docs/assets/screenshots/journals-completed.png`)
![LedgerOS Journals](docs/assets/screenshots/journals-completed.png)

### Bank Reconciliation Workspace (`docs/assets/screenshots/reconciliation.png`)
![LedgerOS Reconciliation](docs/assets/screenshots/reconciliation.png)

### Responsive Mobile Layout — `375x812` (`docs/assets/screenshots/mobile-dashboard.png`)
![LedgerOS Mobile](docs/assets/screenshots/mobile-dashboard.png)

| Screenshot | What It Demonstrates | Verification Reference |
|---|---|---|
| `docs/assets/screenshots/login.png` | Authentication gate & role sign-in | `ledgeros.spec.ts` |
| `docs/assets/screenshots/dashboard.png` | Live cash KPI, revenue/expense summary, and `Assets = Liabilities + Equity Verified` | `ledgeros.spec.ts` test 1 |
| `docs/assets/screenshots/journals-completed.png` | Balanced journal entry created, posted (`POSTED`), and persisted across reload | `ledgeros.spec.ts` test 1 |
| `docs/assets/screenshots/reconciliation.png` | Multipart/CSV bank import form and matched/suggested bank transactions | `ledgeros.spec.ts` test 1 |
| `docs/assets/screenshots/mobile-dashboard.png` | Responsive mobile layout (`375x812`, `0` horizontal overflow) | `ledgeros.spec.ts` test 1 |

---

## 4. Technology Stack

- **Backend**: Python 3.12, Django 5.1.6, Django REST Framework 3.15, SimpleJWT 5.4, `django-filter`, Gunicorn 23
- **Async & Parsing**: Celery 5.4, Redis 7, Pandas 2.2 (CSV parsing)
- **Database**: PostgreSQL 16 (`postgres:16-alpine`), `psycopg[binary]`
- **Frontend**: Next.js 15.5 (App Router), React 19, TypeScript 5.7, Tailwind CSS v4, `lucide-react`
- **Testing**: Pytest, `pytest-django`, `pytest-cov`, Playwright (Chromium)

---

## 5. System Architecture

```mermaid
flowchart LR
    UI["Next.js 15 App Router"] -->|"REST + Bearer JWT (401 Refresh)"| API["Django 5.1 / DRF (/api/v1)"]
    API --> Accounts["accounts (JWT, RBAC, Throttling)"]
    API --> Ledger["ledger (Journals, Reversals, Periods, Decimal Statements)"]
    API --> Banking["banking (CSV Parser, Matcher)"]
    API --> Audit["audit (Immutable AuditEvent)"]
    Ledger --> PG[("PostgreSQL 16")]
    Banking --> PG
    Banking --> Celery["Celery Worker + Redis 7"]
```

---

## 6. Major Workflows

1. **Journal Entry Lifecycle**: `BOOKKEEPER`+ creates `DRAFT` entries (`POST /api/v1/ledger/journals/`); `ACCOUNTANT`/`ADMIN` posts (`post_entry`) or reverses (`reverse`), atomically un-reconciling any matched bank transactions.
2. **Bank CSV Import & Reconciliation**: Upload `.csv` via multipart form or paste CSV (`POST /api/v1/banking/batches/`), auto-score candidates, confirm match (`POST /reconcile/`), or post an adjusting entry (`POST /adjust/`).
3. **Period Close & Statements**: Close open non-overlapping fiscal periods (`POST /periods/{id}/close/`) and inspect Trial Balance, P&L, and Balance Sheet.

---

## 7. Database & Data Model

10 UUID-keyed tables across 4 Django apps:
- `accounts_organization`, `accounts_user` (`ADMIN`, `ACCOUNTANT`, `BOOKKEEPER`, `AUDITOR`)
- `ledger_account`, `ledger_fiscalperiod`, `ledger_journalentry`, `ledger_journalline` (`jl_non_negative`, `jl_exactly_one_side`)
- `banking_bankimportbatch`, `banking_banktransaction` (SHA-256 `fingerprint`), `banking_reconciliationmatch`
- `audit_auditevent` (ORM-enforced append-only immutability)

---

## 8. API Overview

| Prefix | Key Endpoints |
|---|---|
| `/api/v1/health/` | `GET` public healthcheck |
| `/api/v1/auth/` | `register/`, `login/` (throttled), `refresh/`, `me/`, `members/`, `members/{id}/` |
| `/api/v1/ledger/` | `accounts/`, `periods/`, `periods/{id}/close/`, `journals/`, `journals/{id}/post_entry/`, `journals/{id}/reverse/`, `statements/trial-balance/`, `income-statement/`, `balance-sheet/`, `summary/` |
| `/api/v1/banking/` | `batches/`, `transactions/`, `transactions/{id}/candidates/`, `reconcile/`, `adjust/` |
| `/api/v1/audit/` | `events/` (filterable by `action`) |

---

## 9. Authentication & Security

- **Production Secret Guard**: `prod.py` raises `ImproperlyConfigured` if `DJANGO_SECRET_KEY` is `< 32` characters or uses a dev default.
- **Tenant Isolation & RBAC**: All queries filter by `request.user.organization_id`; `AccountSerializer.validate_parent` blocks cross-tenant FK links (`400`).
- **Rate Limiting & Safe Exports**: `anon_auth` DRF throttling (`15/minute`) on login/register; Trial Balance CSV export neutralizes formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`).

---

## 10. Project Directory Structure

```text
ledgeros/
├── backend/
│   ├── config/              # settings/{base,dev,prod,test}.py, urls.py, celery.py, health.py
│   ├── apps/
│   │   ├── accounts/        # Organization, User, JWT, RBAC permissions
│   │   ├── ledger/          # views.py, journal_views.py, statement_views.py, services/{posting,reversal,periods,statements}.py
│   │   ├── banking/         # views.py, tasks.py, services/{csv_parser,matcher}.py
│   │   └── audit/           # Immutable AuditEvent model & views
│   └── tests/               # 5 pytest modules (14 tests)
├── frontend/
│   ├── src/app/             # /, /login, /accounts, /journals, /reconciliation, /statements, /periods, /audit, /team
│   ├── src/components/      # AppShell, CsvImportForm, JournalFormModal, StatusBadge
│   ├── src/lib/             # api.ts (401 refresh), auth.tsx, format.ts, types.ts
│   └── tests/e2e/ledgeros.spec.ts
└── docs/                    # Architecture, DB, API, Security & 8 Audit Reports
```

---

## 11. Local Setup & Running the Application

```bash
cp .env.example .env
docker compose up --build
```
- Frontend: `http://localhost:3101` | Backend: `http://localhost:8101/api/v1`

---

## 12. Automated Testing & Verification Results

| Verification Suite | Result | Scope |
|---|---|---|
| **Pytest (`backend/tests`)** | **14 passed, 0 failed (91% coverage)** | PostgreSQL 16: RBAC, cross-tenant `Account.parent` IDOR, account immutability, overlapping period lock, reversal un-reconciliation, `AuditEvent` immutability, CSV import & statements |
| **Frontend Build** | **Passed (`0` errors)** | `next build` compiled `12/12` static pages |
| **Playwright E2E (`ledgeros.spec.ts`)** | **2 passed (5.7s)** | Accountant journal post + reload persistence + statements + reconciliation; Auditor RBAC + `/team` restriction; 3 viewports (`0` overflow) |

---

## 13. Deployment Notes

- Set `DJANGO_SETTINGS_MODULE=config.settings.prod`, a strong `DJANGO_SECRET_KEY` (`>= 32` chars), `DJANGO_DEBUG=false`, explicit `CORS_ALLOWED_ORIGINS`, and managed PostgreSQL 16 + Redis 7.

---

## 14. Limitations & Known Issues

- **SPA Token Storage**: JWT access/refresh tokens are stored in `localStorage` for SPA simplicity (`HttpOnly` cookies recommended for hardened deployments).
- **Unused Schema Placeholders**: `JournalEntry.is_closing_entry` and `Organization.fiscal_year_start_month` are retained in schema for future closing-entry automation.

---

## 15. Development Roadmap

- Implement automated year-end closing journal entries (`is_closing_entry`) and `HttpOnly` cookie auth.

---

## 16. Documentation Index

- [AUDIT_REPORT.md](docs/AUDIT_REPORT.md) | [FINAL_QUALITY_REPORT.md](docs/FINAL_QUALITY_REPORT.md)
- [FEATURE_VERIFICATION_MATRIX.md](docs/FEATURE_VERIFICATION_MATRIX.md) | [DEFECT_REGISTER.md](docs/DEFECT_REGISTER.md)
- [SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md) | [CODE_QUALITY_REPORT.md](docs/CODE_QUALITY_REPORT.md)
- [E2E_TEST_REPORT.md](docs/E2E_TEST_REPORT.md) | [REMEDIATION_REPORT.md](docs/REMEDIATION_REPORT.md)
- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) | [DATABASE_AND_DATA_MODEL.md](docs/DATABASE_AND_DATA_MODEL.md) | [API_AND_INTEGRATIONS.md](docs/API_AND_INTEGRATIONS.md)

---

## 17. Contributing

1. Branch from `audit/remediation` or `dev`.
2. Keep non-generated source files `<= 200` lines.
3. Run `pytest`, `next build`, and Playwright E2E before opening a pull request.

## License

Copyright 2026 Jimit Chavda. Licensed under the [Apache License, Version 2.0](LICENSE).
