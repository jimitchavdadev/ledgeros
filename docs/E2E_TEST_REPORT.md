# E2E Test Report — LedgerOS

## Test Environment
- **Database:** PostgreSQL 16 (`postgres:16-alpine` on `127.0.0.1:25101`)
- **Backend:** Gunicorn + Django 5.1 (`127.0.0.1:28101`, `config.settings.prod`)
- **Frontend:** Next.js 15 production build (`127.0.0.1:29101`)
- **Browser:** Headless Chromium via Playwright (`frontend/tests/e2e/ledgeros.spec.ts`)

## Verified E2E Results
**2 passed (5.7s), 0 failed:**
1. **Accountant Full Workflow & Responsive Checks:** Demo Accountant login -> Financial Overview (`Assets = Liabilities + Equity Verified`) -> Journal Ledger creation (`E2E Advisory Filing Fee`) -> Post -> `page.reload()` persistence (`POSTED`) -> Statements (`Totals (Balanced)`) -> Bank Reconciliation (`METRO TRANSIT ACH DEPOSIT`) -> Desktop (`1280x800`), Tablet (`768x1024`), Mobile (`375x812`) with `0` horizontal overflow and `0` `pageerror`s.
2. **Auditor RBAC & `/team` Guard:** Demo Auditor login -> Journal creation button hidden -> Audit Trail visible -> Direct navigation to `/team` displays `Access restricted:` alert.
- Artifacts: `test-results/e2e_desktop.png`, `test-results/e2e_tablet.png`, `test-results/e2e_mobile.png`.
