# Deployment Guide — LedgerOS

## Container Images

- `backend/Dockerfile`: Multi-stage `python:3.12-slim` image running Gunicorn as non-root `appuser` with `/api/v1/health/` healthcheck.
- `frontend/Dockerfile`: Multi-stage `node:22-alpine` image producing Next.js standalone server as non-root `appuser`.

## Required Production Environment Variables

- `DJANGO_SECRET_KEY`: High-entropy secret (>= 32 bytes).
- `DJANGO_DEBUG`: `false`.
- `DJANGO_ALLOWED_HOSTS`: Comma-separated production hostnames.
- `DATABASE_URL`: PostgreSQL connection string (`postgresql://user:pass@host:5432/db`).
- `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`: Redis endpoints.
- `CORS_ALLOWED_ORIGINS`: Allowed frontend origin(s).
- `NEXT_PUBLIC_API_URL`: Public HTTPS API base URL baked at frontend build time.
- `SEED_DEMO_ON_START`: Set `false` in production so demo credentials are not created.

## Operations & Recovery

- **Migrations**: `entrypoint.sh` executes `python manage.py migrate --noinput` safely on startup.
- **Database Backups**: Schedule `pg_dump` snapshots of PostgreSQL; journal entries are append/reverse-only.
- **Celery Worker**: Run `celery -A config worker -l info` with at least 2 workers for bank CSV auto-matching.
