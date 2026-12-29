# Day 35 — Incident Handover Record

**Date:** 29 December 2026
**Environment:** Local development pilot rehearsal

## Escalation order

1. Pilot operator — reports the issue and captures initial evidence.
2. Application technical owner — investigates application, database
   and model service health.
3. Engineering lead / mentor — handles unresolved or high-impact issues.

Actual names and contact details must be confirmed before a live pilot.

## Initial handover checklist

The person reporting the incident provides:

- Incident time and affected service.
- Description of user impact.
- Exact error message and request ID, if available.
- Recent deployment or configuration changes.
- Checks already completed.
- Relevant logs with secrets and personal data removed.

## First checks by the technical owner

1. Check application pods and deployment status.
2. Check `/health/live` and `/health/ready`.
3. Check PostgreSQL container health and logs.
4. Check Ollama availability and model gateway errors.
5. Review request logs, traces and budget rejections.
6. Decide whether to restore service, disable an affected feature,
   or escalate.

## Handover rules

- Preserve audit evidence.
- Never share passwords, API keys, tokens or personal HR records.
- Do not bypass budget, access-control or security safeguards.
- Record every action and its result.
- Confirm recovery with health checks before closing the incident.

## Current rehearsal findings

- PostgreSQL recovered after being restarted.
- API liveness returned HTTP 200.
- API readiness returned HTTP 200 after database recovery.
- Backup restored successfully into an isolated database.
- Distinct-image rollback remains unverified.
- Production alert routing and cloud deployment remain unverified.

## Contacts

Technical owner: To be confirmed.
Engineering lead / mentor: To be confirmed.
Incident communication channel: To be confirmed.
