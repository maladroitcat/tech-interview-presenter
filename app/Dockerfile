# Slim base — smaller image = faster pulls, less attack surface
FROM python:3.11-slim

# Deterministic non-root UID/GID so Kubernetes can enforce runAsNonRoot
ARG APP_UID=1001
ARG APP_GID=1001
RUN groupadd -g ${APP_GID} appuser \
    && useradd -m -u ${APP_UID} -g appuser appuser

WORKDIR /app

# Dependencies first — Docker layer cache optimization
# This layer only rebuilds when requirements.txt changes, not on code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code and templates
COPY app.py .
COPY templates/ ./templates/

# Ensure runtime files are owned by the app user
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 5001

# Health check for Docker and Kubernetes liveness probes
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5001/health')"

# Gunicorn: production WSGI server — NOT Flask's dev server
# 2 workers handles the AI API latency gracefully
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "2", "--timeout", "60", "app:app"]
