# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=5000 \
    DB_PATH=/data/resume.db

WORKDIR /app

COPY backend/api/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/api/ .

# Run as an unprivileged user; /data holds the SQLite database (volume).
RUN useradd --system --uid 10001 --no-create-home app \
    && mkdir -p /data && chown app:app /data
USER app

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=2)" || exit 1

# 2 workers + threads is plenty for a resume site; SQLite runs in WAL mode.
# --preload runs DB setup once in the master before workers fork.
CMD ["gunicorn", "--preload", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", \
     "--timeout", "30", "--access-logfile", "-", "main:app"]
