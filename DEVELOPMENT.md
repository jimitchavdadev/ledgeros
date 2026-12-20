# Development Guide — LedgerOS

## Prerequisites

- Docker & Docker Compose (or Python 3.12+, Node 22+, PostgreSQL 16+, Redis 7+)

## Local Containerized Workflow

```bash
cp .env.example .env
docker compose build
docker compose up -d
```

Note: On Linux hosts where Docker bridge `veth` creation is restricted, build with `docker build --network=host` and run services on host networking with `DATABASE_URL=postgresql://postgres@127.0.0.1:5432/ledgeros`.

## Backend Commands

```bash
# Run migrations and seed demo data
python manage.py migrate
python manage.py seed_demo --if-empty

# Run pytest with coverage
DJANGO_SETTINGS_MODULE=config.settings.test pytest --cov=apps --cov-report=term-missing
```

## Frontend Commands

```bash
cd frontend
npm install
npm run typecheck
npm run dev       # http://localhost:3101
npm run build
npm run test:e2e  # Playwright against running full stack
```
