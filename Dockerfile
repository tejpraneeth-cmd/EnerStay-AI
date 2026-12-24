# Multi-stage Dockerfile for EnerStay AI (Render Free Web Service)

# Stage 1: Build the React/Vite production frontend
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# Stage 2: Python 3.12 runtime + FastAPI + pre-generated ML artifact
FROM python:3.12-slim AS runtime
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENERSTAY_PUBLIC_DEMO=true \
    ENERSTAY_MAX_SESSIONS=6 \
    ENERSTAY_SESSION_TTL_SECONDS=900 \
    ENERSTAY_MAX_GUEST_ROOMS=20 \
    ENERSTAY_MAX_HISTORY_RECORDS=1000

COPY pyproject.toml requirements.txt README.md ./
COPY src/ ./src/
RUN pip install --no-cache-dir -r requirements.txt uvicorn[standard] \
    && pip install --no-cache-dir --no-deps -e .

# Reproducibly generate the 20-guest-room ML bundle once at build time
RUN python -m smart_hotel_energy.ml.trainer \
    --days 90 --rooms 20 --interval 900 --seed 42 \
    --out artifacts/hotel_ml_bundle.joblib

# Copy built React production bundle into the exact path expected by api/main.py
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

EXPOSE 10000
CMD ["sh", "-c", "uvicorn smart_hotel_energy.api.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
