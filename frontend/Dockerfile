# ==============================================================================
# Multi-stage Dockerfile for CheatClip Pro (React + Vite + FastAPI + FFmpeg)
# Build from the repository root: docker build -f frontend/Dockerfile .
# ==============================================================================

# ── Stage 1: Build React Frontend ─────────────────────────────────────────────
# Capacitor CLI and concurrently in package.json require Node.js >=22.
FROM node:22-alpine AS frontend-builder
WORKDIR /app

# Install frontend dependencies from the frontend project
COPY frontend/package.json frontend/package-lock.json ./
RUN npm install --package-lock-only --ignore-scripts --no-audit && npm ci

# Copy frontend source only and build the production bundle
COPY frontend/ ./
RUN npm run build

# ── Stage 2: Runtime Environment (FastAPI + FFmpeg + Python) ──────────────────
FROM python:3.11-slim AS runner
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    HOST=0.0.0.0

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# The repository-root requirements file matches the backend dependency set.
COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Backend lives at the repository root, outside frontend/.
COPY backend ./backend

# Copy built frontend dist from Stage 1
COPY --from=frontend-builder /app/dist ./dist

RUN mkdir -p temp exports uploads fonts

EXPOSE 8000

# Check the actual FastAPI health endpoint (not the SPA fallback route).
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
  CMD curl --fail --silent --show-error http://localhost:8000/api/health || exit 1

CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
