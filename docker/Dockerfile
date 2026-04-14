# =============================================================================
# KYC-API Dockerfile - Optimized Multi-Stage Build
# =============================================================================
# Stage 1: Builder - Install dependencies and build wheels
# Stage 2: Runtime - Minimal production image
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Builder
# -----------------------------------------------------------------------------
FROM python:3.11-slim-bookworm AS builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    cmake \
    git \
    git-lfs \
    libopenblas-dev \
    liblapack-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
ENV POETRY_HOME=/opt/poetry
ENV POETRY_VERSION=1.8.0
RUN python -m pip install --no-cache-dir poetry==$POETRY_VERSION

# Set working directory
WORKDIR /app

# Copy dependency files first (for layer caching)
COPY pyproject.toml poetry.lock* ./

# Configure Poetry: no virtualenv, install to system
RUN poetry config virtualenvs.create false

# Install dependencies (without dev dependencies)
RUN poetry install --no-interaction --no-ansi --only main --no-root

# Copy source code
COPY src/ ./src/
COPY scripts/ ./scripts/

# Install the project itself
RUN poetry install --no-interaction --no-ansi --only main

# -----------------------------------------------------------------------------
# Stage 2: Runtime
# -----------------------------------------------------------------------------
FROM python:3.11-slim-bookworm AS runtime

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    libopenblas0 \
    liblapack3 \
    libgomp1 \
    ffmpeg \
    libsm6 \
    libxext6 \
    libgl1-mesa-glx \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create non-root user for security
RUN groupadd --gid 1000 kyc \
    && useradd --uid 1000 --gid kyc --shell /bin/bash --create-home kyc

# Set working directory
WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY --from=builder /app/src ./src
COPY --from=builder /app/scripts ./scripts

# Copy configuration files
COPY gunicorn.conf.py ./
COPY main.py ./

# Create directories for logs and weights
RUN mkdir -p /app/logs /app/weights /app/tmp \
    && chown -R kyc:kyc /app

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src \
    ENVIRONMENT=production \
    LOG_FOLDER=/app/logs \
    TEMP_FOLDER=/app/tmp \
    PORT=5000

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Switch to non-root user
USER kyc

# Run with gunicorn
CMD ["gunicorn", "--config", "gunicorn.conf.py", "kyc_api.app.flask.app:create_app()"]
