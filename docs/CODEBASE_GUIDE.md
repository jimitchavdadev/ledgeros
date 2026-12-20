# Codebase Guide — LedgerOS: Financial Operations Platform (F01)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Directory & File Inventory
Total tracked source/config files (excluding `node_modules`, `.next`, `.git`, build caches): **117**

```text
.dockerignore
.env.example
.gitignore
API.md
CHANGELOG.md
DATABASE.md
DECISIONS.md
DEPLOYMENT.md
DEVELOPMENT.md
PROJECT_STATUS.md
README.md
ROADMAP.md
SYSTEM_DESIGN.md
TESTING.md
docker-compose.yml
backend/.coverage
backend/Dockerfile
backend/entrypoint.sh
backend/manage.py
backend/pytest.ini
backend/requirements.txt
backend/test_db.sqlite3
backend/apps/__init__.py
backend/apps/accounts/__init__.py
backend/apps/accounts/apps.py
backend/apps/accounts/models.py
backend/apps/accounts/permissions.py
backend/apps/accounts/serializers.py
backend/apps/accounts/urls.py
backend/apps/accounts/views.py
backend/apps/accounts/migrations/0001_initial.py
backend/apps/accounts/migrations/__init__.py
backend/apps/audit/__init__.py
backend/apps/audit/apps.py
backend/apps/audit/models.py
backend/apps/audit/serializers.py
backend/apps/audit/services.py
backend/apps/audit/urls.py
backend/apps/audit/views.py
backend/apps/audit/migrations/0001_initial.py
backend/apps/audit/migrations/__init__.py
backend/apps/banking/__init__.py
backend/apps/banking/apps.py
backend/apps/banking/models.py
backend/apps/banking/serializers.py
backend/apps/banking/tasks.py
backend/apps/banking/urls.py
backend/apps/banking/views.py
backend/apps/banking/migrations/0001_initial.py
backend/apps/banking/migrations/__init__.py
backend/apps/banking/services/__init__.py
backend/apps/banking/services/csv_parser.py
backend/apps/banking/services/matcher.py
backend/apps/ledger/__init__.py
backend/apps/ledger/apps.py
backend/apps/ledger/models.py
backend/apps/ledger/serializers.py
backend/apps/ledger/statement_views.py
backend/apps/ledger/urls.py
backend/apps/ledger/views.py
backend/apps/ledger/management/__init__.py
backend/apps/ledger/management/commands/__init__.py
backend/apps/ledger/management/commands/seed_demo.py
backend/apps/ledger/migrations/0001_initial.py
backend/apps/ledger/migrations/__init__.py
backend/apps/ledger/services/__init__.py
backend/apps/ledger/services/coa_seed.py
backend/apps/ledger/services/periods.py
backend/apps/ledger/services/posting.py
backend/apps/ledger/services/statements.py
backend/config/__init__.py
backend/config/celery.py
backend/config/health.py
backend/config/urls.py
backend/config/wsgi.py
backend/config/settings/__init__.py
backend/config/settings/base.py
backend/config/settings/dev.py
backend/config/settings/prod.py
backend/config/settings/test.py
... (37 more files)
```

## 2. Entry Points & Key Files
- **Frontend entry/pages:**
- `frontend/src/app/page.tsx`
- `frontend/src/app/accounts/page.tsx`
- `frontend/src/app/audit/page.tsx`
- `frontend/src/app/journals/page.tsx`
- `frontend/src/app/login/page.tsx`
- `frontend/src/app/periods/page.tsx`
- `frontend/src/app/reconciliation/page.tsx`
- `frontend/src/app/statements/page.tsx`
- `frontend/src/app/team/page.tsx`
- **Test suites:**
- `backend/test_db.sqlite3`
- `backend/tests/__init__.py`
- `backend/tests/conftest.py`
- `backend/tests/test_auth_rbac.py`
- `backend/tests/test_banking_reconciliation.py`
- `backend/tests/test_edge_cases_and_seed.py`
- `backend/tests/test_journal_invariants.py`
- `backend/tests/test_periods_statements.py`
- `frontend/tests/e2e/ledgeros.spec.ts`

## 3. Dependency Management
- **Backend packages:** Django, celery, dj-database-url, django-cors-headers, django-filter, djangorestframework, djangorestframework-simplejwt, gunicorn, pandas, psycopg[binary], pytest, pytest-cov, pytest-django, redis
- **Frontend packages:** @playwright/test, @tailwindcss/postcss, @types/node, @types/react, @types/react-dom, lucide-react, next, react, react-dom, tailwindcss, typescript
