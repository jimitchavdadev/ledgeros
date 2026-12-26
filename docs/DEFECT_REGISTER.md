# Defect Register — LedgerOS

| ID | Priority | Description | Root Cause | Actual Fix | Verification | Status |
|---|---|---|---|---|---|---|
| LO-01 | **P0** | Hardcoded `SECRET_KEY` fallback in `prod.py` | Static default in `base.py` | Ephemeral `secrets.token_urlsafe(48)` in `base.py`; `ImproperlyConfigured` in `prod.py` | `prod.py` + live Gunicorn startup | **Resolved** |
| LO-02 | **P0** | Reversing reconciled entry leaves `BankTransaction=MATCHED` | `reverse_journal_entry` ignored `is_reconciled` | Extracted `reversal.py` to atomically un-reconcile & reset `BankTransaction` | `test_reverse_reconciled_entry_*` | **Resolved** |
| LO-03 | **P0** | Cross-tenant IDOR on `Account.parent` FK | Missing org check in `AccountSerializer` | Added `validate_parent` scoping to `request.user.organization` | `test_cross_tenant_parent_idor_*` | **Resolved** |
| LO-04 | **P0** | Bookkeeper can flip `account_type`/`normal_balance` | Unrestricted `AccountViewSet` + serializer | Restricted write actions to `CanPostOrReconcile` + activity immutability + audit | `test_cross_tenant_parent_idor_*` | **Resolved** |
| LO-05 | **P0** | Overlapping `FiscalPeriod` bypasses `CLOSED` lock | Missing overlap check + `.first()` check | Added overlap validation in `FiscalPeriodSerializer` + check all periods | `test_overlapping_fiscal_period_*` | **Resolved** |
| LO-06 | **P1** | `next_entry_number` race & `>=10000` sort bug | String `order_by("-entry_number")` without lock | `Organization.select_for_update()` + integer max suffix parsing | `posting.py` + Pytest | **Resolved** |
| LO-07 | **P1** | `500` on `DoesNotExist` & invalid `?as_of=` date | Uncaught exceptions in views/`_parse_date` | Added `404` & `400` DRF handlers | `test_overlapping_fiscal_period_*` | **Resolved** |
| LO-08 | **P1** | `PATCH /ledger/journals/{id}/` broken | `partial=True` omitted in `update()` | Passed `partial=kwargs.get("partial", False)` | `test_reverse_reconciled_entry_*` | **Resolved** |
| LO-09 | **P1** | Missing auth throttle, 401 refresh, `/team` guard, `AuditEvent` guard | Missing config & UI checks | Added `ScopedRateThrottle`, `tryRefreshToken`, `/team` guard, `AuditEvent.save/delete` guard | Pytest + Playwright E2E | **Resolved** |
| LO-10 | **P2** | Pandas `float()` rounding, CSV formula injection, `formatCurrency` crash | Float conversion & unescaped CSV | Pure `Decimal` `statements.py`, `_csv_safe`, `try/catch` in `formatCurrency`, multipart file input | Pytest + `next build` | **Resolved** |
