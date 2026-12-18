# E-Pharma backend (FastAPI) as a container image.
# Build from the repository root:  docker build -t epharma-backend ./backend
FROM python:3.12-slim

# Python: no .pyc files, log lines are written straight away (important for Docker logs)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# 1) dependencies first, so Docker can reuse this layer when only the code changes
COPY requirements.txt .
RUN pip install -r requirements.txt

# 2) the application code (tests and secrets are left out by .dockerignore)
COPY app ./app
COPY seed.py check_ai.py ./
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
# (remove Windows line endings in case Git added them, otherwise "sh: not found")
RUN sed -i "s/\r$//" /usr/local/bin/docker-entrypoint.sh

# 3) run as a normal user, not root; the database and uploads live in /data (a Docker volume)
RUN useradd --create-home --uid 1000 epharma \
    && mkdir -p /data \
    && chown epharma /data \
    && chmod +x /usr/local/bin/docker-entrypoint.sh
USER epharma

ENV DATABASE_URL=sqlite:////data/epharma.db \
    UPLOAD_DIR=/data/storage/prescriptions \
    PRODUCT_IMAGE_DIR=/data/storage/product-images \
    DOCUMENT_DIR=/data/storage/pharmacy-documents \
    LOG_FORMAT=json

EXPOSE 8000

# Docker marks the container "unhealthy" if /health stops answering
HEALTHCHECK --interval=15s --timeout=3s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status == 200 else 1)"

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
