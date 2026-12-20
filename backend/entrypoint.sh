#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  python manage.py migrate --noinput
fi

if [ "${SEED_DEMO_ON_START:-true}" = "true" ]; then
  python manage.py seed_demo --if-empty
fi

exec "$@"
