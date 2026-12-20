# API and Integrations — LedgerOS: Financial Operations Platform (F01)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. API Architecture
JSON-over-HTTP REST API serving the frontend application and automated test clients.

## 2. Detected Endpoints
- `HTTP /register/`
- `HTTP /login/`
- `HTTP /refresh/`
- `HTTP /me/`
- `HTTP /members/`
- `HTTP /members/<uuid:pk>/`
- `HTTP /events/`
- `HTTP /batches/`
- `HTTP /transactions/`
- `HTTP /transactions/<uuid:pk>/candidates/`
- `HTTP /transactions/<uuid:pk>/reconcile/`
- `HTTP /transactions/<uuid:pk>/adjust/`
- `HTTP /statements/trial-balance/`
- `HTTP /statements/income-statement/`
- `HTTP /statements/balance-sheet/`
- `HTTP /summary/`
- `HTTP /api/v1/health/`
- `HTTP /api/v1/auth/`
- `HTTP /api/v1/ledger/`
- `HTTP /api/v1/banking/`
- `HTTP /api/v1/audit/`

## 3. Validation & Error Responses
- Malformed JSON or missing required parameters return `400 Bad Request` or `422 Unprocessable Entity`.
- Missing resources return `404 Not Found`.
