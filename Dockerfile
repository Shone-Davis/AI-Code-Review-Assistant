FROM python:3.12-slim

# Show logs immediately instead of buffering them.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /srv


COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY celery_worker.py start.sh ./


CMD ["./start.sh"]