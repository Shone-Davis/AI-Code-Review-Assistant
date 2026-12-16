#!/bin/sh
set -e
if [ "$SERVICE_ROLE" = "worker" ]; then
  exec celery -A celery_worker.celery_app worker --loglevel=info --concurrency=2
else
  exec gunicorn -w 2 -b "0.0.0.0:${PORT:-5000}" app.main:app
fi
