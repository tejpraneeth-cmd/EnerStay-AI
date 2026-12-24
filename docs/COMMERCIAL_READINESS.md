# Security, Privacy & Commercial Readiness Assessment

> **Status:** Academic & Local Prototype Only — **Not** ready for unsupervised commercial hotel deployment or public internet exposure.

---

## 1. Security & Privacy Audit Summary

| Area | Current Prototype State | Commercial Deployment Requirement |
|---|---|---|
| **Network Binding & CORS** | Localhost-only (`127.0.0.1:8000`); CORS restricted to `localhost:5173` / `127.0.0.1:5173`. | Reverse proxy with TLS 1.3, strict domain allowlist, and network segmentation for IoT VLANs. |
| **API Authentication** | Unauthenticated local prototype API (no login/RBAC). | OAuth2/OIDC or JWT RBAC separating Front Desk, Housekeeping, Engineering, and Device tokens. |
| **Input Validation** | Pydantic schemas (`ge`/`le`, `Literal` enums) reject invalid payloads with HTTP `422`; Python math rejects `NaN`/`Inf`/`bool`. | Maintain strict schema validation + rate limiting + payload size caps. |
| **Guest Privacy & PII** | Zero personal guest data stored; uses only synthetic room/stay refs (`STAY-room_101`). | Keep PII out of energy telemetry; integrate with PMS via opaque tokenized stay IDs. |
| **Persistence & Backup** | In-memory `SimulationRuntime` (resets on backend restart) + bounded `5,000`-record deque + optional CSV export. | ACID database (e.g., PostgreSQL/TimescaleDB) with automated encrypted backups and audit trails. |
| **Multi-User / Multi-Hotel** | Single shared `RuntimeService` protected by `threading.RLock()`. | Tenant-isolated multi-hotel schemas and distributed message broker (MQTT/Kafka). |
| **Electrical Safety** | Software-simulated protection only; no physical relay switching. | Certified MCB/RCCB/SPD hardware protection independent of software, installed by licensed electricians. |
