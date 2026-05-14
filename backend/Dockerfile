# Multi-stage build for backend API
FROM python:3.12-slim as builder

WORKDIR /app

# Install dependencies
COPY backend/api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Final stage
FROM python:3.12-slim

WORKDIR /app

# Copy Python packages from builder
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin/ /usr/local/bin/

# Copy app code
COPY backend/api/ .

# Create data directory for SQLite database
RUN mkdir -p /data

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health'); print('healthy')" || exit 1

# Environment variables
ENV FLASK_APP=main.py
ENV FLASK_ENV=production
ENV PORT=5000
ENV DB_PATH=/data/resume.db

# Run with gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "30", "main:app"]
