# LedgerOS — Project Status

**Branch:** `audit/remediation`  
**Status:** Remediated & Verified (Grade B+ / Demonstration Ready)

## Verified Capabilities
- **Double-Entry General Ledger**: Balanced `DRAFT`/`POSTED`/`REVERSED` journal workflow, `PATCH` partial draft edits, atomic `select_for_update()` entry numbering, and atomic un-reconciliation on reversal.
- **Chart of Accounts & Fiscal Periods**: Organization-scoped `Account.parent` FK validation, account immutability after activity, non-overlapping `FiscalPeriod` date validation, and multi-period `CLOSED` lock enforcement.
- **Bank CSV Reconciliation**: Multipart file & text CSV import with SHA-256 deduplication, `is_finite`/non-zero amount validation, same-account adjustment guard, and `404` handling.
- **Statements & Audit Trail**: Exact `Decimal` financial statements, CSV formula-injection neutralization, `is_cash_account` cash KPI, and append-only `AuditEvent` immutability.
- **RBAC & Rate Limiting**: 4 roles (`ADMIN`, `ACCOUNTANT`, `BOOKKEEPER`, `AUDITOR`), `anon_auth` DRF throttling, `401` JWT refresh retry, and `/team` admin route guard.
