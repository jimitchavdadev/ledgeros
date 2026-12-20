# Development and Setup — LedgerOS: Financial Operations Platform (F01)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Environment Variables (`.env.example`)
- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `DATABASE_URL`
- `REDIS_URL`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `CORS_ALLOWED_ORIGINS`
- `NEXT_PUBLIC_API_URL`

## 2. Setup Instructions (from `README.md`)
# LedgerOS — Financial Operations Platform

LedgerOS provides small organizations with auditable double-entry bookkeeping, bank CSV reconciliation, formal accounting period close, role-based access control, and live financial statements.

## Core Capabilities

- **Double-Entry General Ledger**: Strict debit/credit balance validation in serializers, atomic service layer (`transaction.atomic()`), and PostgreSQL check constraints (`jl_non_negative`, `jl_exactly_one_side`). Posted entries are immutable and corrected solely via linked reversing entries.
- **Chart of Accounts**: Hierarchical accounts across `ASSET`, `LIABILITY`, `EQUITY`, `REVENUE`, and `EXPENSE` with enforced normal balances and cash/bank account tagging.
- **Bank Statement Import & Reconciliation**: Pandas-powered CSV ingestion with SHA-256 row fingerprinting for idempotent duplicate rejection, asynchronous Celery + Redis candidate scoring, match confirmation, and one-click adjusting entries.
- **Fiscal Period Close**: Validates zero pending draft entries and balanced trial balance before locking periods (`CLOSED`) against retroactive postings.
- **Financial Statements**: Live Trial Balance (with CSV export), Income Statement (P&L), and Balance Sheet verifying `Assets = Liabilities + Equity`.
- **RBAC & Immutable Audit Trail**: Four least-privilege roles (`ADMIN`, `ACCOUNTANT`, `BOOKKEEPER`, `AUDITOR`) backed by JWT authentication and append-only `AuditEvent` logging.

## Technology Stack

- **Frontend**: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS v4, Lucide icons
- **Backend**: Python 3.12, Django 5.1, Django REST Framework, SimpleJWT, Pandas
- **Async & Data**: PostgreSQL 16, Redis 7, Celery 5.4
- **Testing & Delivery**: Pytest, pytest-cov, Playwright, Multi-stage Docker

## Quick Start

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: `http://localhost:3101`
- Backend API: `http://localhost:8101/api/v1`
- Healthcheck: `http://localhost:8101/api/v1/health/`

Demo dataset credentials (seeded automatically when `SEED_DEMO_ON_START=true`, clearly labeled as demo data):
- Admin: `admin@ledgeros.demo` / `DemoPass123!`
- Accountant: `accountant@ledgeros.demo` / `DemoPass123!`
- Bookkeeper: `bookkeeper@ledgeros.demo` / `DemoPass123!`
- Auditor: `auditor@ledgeros.demo` / `DemoPass123!`

## Documentation Index

- [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md)
- [DATABASE.md](DATABASE.md)
- [API.md](API.md)
- [DEVELOPMENT.md](DEVELOPMENT.md)
- [TESTING.md](TESTING.md)
- [DEPLOYMENT.md](DEPLOYMENT.md)
- [DECISIONS.md](DECISIONS.md)
- [ROADMAP.md](ROADMAP.md)
- [PROJECT_STATUS.md](PROJECT_STATUS.md)
- [CHANGELOG.md](CHANGELOG.md)

