# Remediation Report — LedgerOS

## Summary of Changes
1. **Security & Config:** Hardened `prod.py` `DJANGO_SECRET_KEY` check, added `anon_auth` DRF throttling, added ISO-4217 currency validation, and enforced `AuditEvent` immutability.
2. **Financial & DB Integrity:** Implemented atomic reversal un-reconciliation (`reversal.py`), `Account.parent` tenant validation, account-type/activity immutability, non-overlapping `FiscalPeriod` validation, `select_for_update()` entry numbering, `PATCH` partial journal updates, `400`/`404` error handling, and `Decimal` statements + CSV sanitization.
3. **Frontend & Tests:** Added `401` refresh retry in `lib/api.ts`, `try/catch` in `formatCurrency`, multipart file upload in `CsvImportForm.tsx`, error banners & filters in `statements/page.tsx` & `audit/page.tsx`, `/team` RBAC guard, and expanded Pytest (`14` tests) + Playwright E2E (`2` tests).
