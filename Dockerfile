FROM python:3.12-slim

# Show logs immediately instead of buffering them.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /srv


COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY celery_worker.py .


CMD ["sh", "-c", "gunicorn -w 2 -b 0.0.0.0:${PORT:-5000} app.main:app"]