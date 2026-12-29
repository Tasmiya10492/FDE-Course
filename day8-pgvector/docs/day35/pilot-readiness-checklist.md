# Day 35 — Pilot Readiness Checklist

**Date:** 29 December 2026
**Environment:** Local WSL, Docker and Kubernetes kind

## 1. Backup and recovery

- [x] PostgreSQL backup created.
- [x] Backup archive validated.
- [x] Restore performed in a fresh isolated database.
- [x] Twelve application tables verified.
- [x] pgvector extension verified.
- [ ] Application-level data comparison completed.
- [ ] Full application recovery tested against restored database.

Evidence: restore-log.md

## 2. Application operations

- [x] Application liveness endpoint verified.
- [x] Database readiness endpoint recovered successfully.
- [x] Operational runbook created.
- [x] Incident handover procedure documented.
- [ ] Distinct known-good image rollback demonstrated.

Evidence: operations-runbook.md and incident-handover.md

## 3. Budget and model controls

- [x] Daily cost limit configured: $1.00.
- [x] Daily token limit configured: 100,000.
- [x] Simple model configured: qwen2.5:0.5b.
- [x] Primary model configured: qwen3.5:2b.
- [x] No fallback model configured.
- [x] Budget and model gateway tests previously passed.
- [x] Kill switch implementation and tests inspected.
- [x] Circuit breaker implementation and tests inspected.
- [x] Circuit breaker failure, blocking and recovery demonstrated in isolation.
- [x] Runtime kill switch operation demonstrated in an isolated test process.
- [ ] Actual budget and token usage reviewed after a pilot session.

## 4. Logging and monitoring

- [x] OpenTelemetry tracing previously demonstrated.
- [x] Jaeger UI available locally.
- [x] Request logging and audit controls implemented.
- [ ] Automated alert delivery verified.
- [ ] Incident notification contacts confirmed.

## 5. Deployment and security

- [x] Local Kubernetes deployment inspected.
- [x] Readiness and liveness probes configured.
- [x] Database configuration references a Kubernetes Secret.
- [ ] Distinct production-ready image verified.
- [ ] Production cloud deployment completed.
- [ ] Production identity and network configuration validated.
- [ ] Production secrets and access controls reviewed.

## 6. Pilot decision

**Current status: LOCAL REHEARSAL COMPLETED; LIVE PILOT NOT YET APPROVED.**

Successful:
- Database recovery.
- Backup archive validation.
- Isolated database restore.
- Application liveness and readiness recovery.
- Operational and incident documentation.

Outstanding:
- Distinct-image rollback.
- Application-level restore validation.
- Automated alert delivery.
- Production cloud and identity validation.
- Training feedback and final review.

Do not describe this local rehearsal as production readiness.

## 7. Day 35 verification

- [x] 25 targeted tests passed.
- [x] Ruff checks passed for `src` and the relevant Day 29/Day 34/API test files.
- [ ] Full repository lint clean — two unrelated existing issues remain in `tests/test_day30_gate3.py`.
- [x] Telemetry deprecation warning observed; no test failures.

