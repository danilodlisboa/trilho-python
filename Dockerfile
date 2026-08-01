# ==============================================================================
# Multi-Stage Dockerfile for Trilho (FastAPI & MongoDB)
# Optimized for GCP Cloud Run, AWS AppRunner/ECS, Azure Container Apps & Local
# ==============================================================================

# STAGE 1: Builder Stage
FROM ghcr.io/astral-sh/uv:latest AS uv_installer
FROM python:3.12-slim-bookworm AS builder

# Set Python build environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_SYSTEM_PYTHON=1

WORKDIR /app

# Copy uv binary from installer stage
COPY --from=uv_installer /uv /uvx /bin/

# Copy dependency manifests
COPY pyproject.toml requirements.txt ./

# Install production dependencies without dev tools into system python
RUN uv pip install --no-cache -r requirements.txt

# ==============================================================================
# STAGE 2: Final Runtime Stage (Security Hardened & Non-Root)
# ==============================================================================
FROM python:3.12-slim-bookworm AS runtime

# Set environment variables for production runtime
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    ENVIRONMENT=production \
    ENABLE_SEED_ENDPOINT=false \
    PORT=8000

# Create non-root user and group for security standards (CIS Benchmark)
RUN groupadd -g 10001 appuser && \
    useradd -u 10001 -g appuser -s /bin/bash -m appuser

WORKDIR /app

# Copy installed site-packages and binaries from builder
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application source code (tools/ and .env are excluded by .dockerignore)
COPY app ./app

# Set ownership to non-root user
RUN chown -R appuser:appuser /app

# Switch to non-root user context
USER appuser

# Expose port (Cloud Run sets PORT=8080, default to 8000 for local/AWS)
EXPOSE ${PORT}

# Container healthcheck for local and orchestration platforms
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/login')" || exit 1

# Launch production server bound to $PORT dynamically
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 2"]
