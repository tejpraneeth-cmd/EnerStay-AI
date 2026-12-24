# Security Policy

## Scope
**EnerStay AI** is an academic software simulation prototype designed to run locally on `127.0.0.1` (localhost). It is **not** hardened for public internet exposure or unsupervised commercial hotel deployment.

## Current Security Posture
- FastAPI binds to `127.0.0.1` by default, with CORS restricted to local Vite origins (`http://localhost:5173`, `http://127.0.0.1:5173`).
- Request payloads are validated using Pydantic schemas (`HTTP 422` on invalid bounds/enums); numerical helpers reject `NaN`, `Inf`, and booleans.
- No personal guest information (PII) is collected; only synthetic room/stay references (`STAY-room_101`) are used.
- No authentication, RBAC, or TLS termination is enabled in this local prototype.

## Reporting Issues
If you discover a security or electrical-safety-logic defect in this repository, please open a private issue or contact the repository maintainer directly before publishing details.
