# LedgerOS — Testing Guide

## Backend Tests (Pytest + Coverage against PostgreSQL 16)
```bash
cd backend
DATABASE_URL=postgresql://ledgeros:ledgeros_dev_pass@127.0.0.1:5501/ledgeros \
DJANGO_SETTINGS_MODULE=config.settings.test \
DJANGO_SECRET_KEY=replace-with-32-byte-secret-in-test \
pytest -v --cov=apps --cov-report=term-missing
```
Latest verified run: **14 passed, 91% coverage** (`1,246` statements) against PostgreSQL 16.

## Frontend Build & E2E Tests (Playwright)
```bash
cd frontend
npm run build
E2E_BASE_URL=http://127.0.0.1:3101 npx playwright test
```
Latest verified run: **2 passed (5.7s)** covering accountant journal post + reload persistence + statements + reconciliation, auditor RBAC + `/team` restriction, and desktop/tablet/mobile responsive viewports.
