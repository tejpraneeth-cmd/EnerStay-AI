# EnerStay AI — Cloud Deployment & Rollback Guide

## 1. Deployment Architecture (`portfolio-deployment` Branch)
- **Platform:** Render Free Web Service (`$0/month`, `512 MB` RAM, `0.1 vCPU`, `750` free instance hours/month).
- **Single-Service Container (`Dockerfile`):**
  1. Stage 1 (`node:22-alpine`) runs `npm ci` and `npm run build` to produce `frontend/dist`.
  2. Stage 2 (`python:3.12-slim`) installs Python dependencies, installs `smart_hotel_energy`, and generates `artifacts/hotel_ml_bundle.joblib` (`90` days, `20` guest rooms, `900 s`, seed `42`) **once at build time**.
  3. Starts `uvicorn smart_hotel_energy.api.main:app --host 0.0.0.0 --port ${PORT:-10000}` with health check `/api/health`.

## 2. Public Demo Isolation & Resource Restrictions
When `ENERSTAY_PUBLIC_DEMO=true` (enabled in cloud, disabled locally on Windows):
- **Per-Visitor Session Isolation:** Each visitor receives an opaque `HttpOnly`, `SameSite=Lax` cookie (`enerstay_session`) mapped to an isolated `RuntimeService` instance.
- **Shared Immutable ML Bundle:** `load_model_bundle` caches the `ModelBundle` in memory by `(resolved_path, mtime_ns, size)` so visitors do not duplicate ML memory.
- **Bounded Resources:** Max `6` active LRU sessions (`15`-minute idle TTL), max `20` guest rooms (`22` total zones), max `1,000` history records per session, max `240`-minute savings comparison, and per-session rate limiting (`HTTP 429`).
- **Ephemeral Storage:** Render free tier uses ephemeral disk; simulation state resets on container restart or 15-minute idle spin-down (cold start ~1 minute).

## 3. Rollback Instructions
1. Local Windows mode (`main` branch and `v1.0.0` tag) is completely untouched.
2. To roll back cloud deployment on Render: redeploy a previous commit from Render's **Events** tab or suspend/delete the Render web service.
3. To revert locally: `git checkout main`.
