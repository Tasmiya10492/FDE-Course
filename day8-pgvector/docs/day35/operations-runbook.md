# Day 35 — HR Policy Assistant Pilot Operations Runbook

**Date:** 29 December 2026
**Environment:** Local WSL + Docker + Kubernetes kind
**Status:** Local pilot rehearsal; not production cloud deployment.

## 1. System overview

- API: FastAPI HR Policy Assistant
- Database: PostgreSQL with pgvector
- Model service: Ollama
- Container orchestration: Kubernetes kind
- Observability: OpenTelemetry and Jaeger
- Kubernetes namespace: default
- Deployment: hr-assistant

## 2. Start the services

### Start PostgreSQL

    docker start day8-pgvector-db
    docker ps --filter "name=day8-pgvector-db"

Wait until the container reports healthy.

### Check Kubernetes

    kubectl config current-context
    kubectl get nodes
    kubectl get deployment hr-assistant
    kubectl get pods

### Start the application if scaled to zero

    kubectl scale deployment/hr-assistant --replicas=1
    kubectl rollout status deployment/hr-assistant

### Verify health

    kubectl port-forward deployment/hr-assistant 8000:8000

Keep port-forward running in a terminal. In another terminal:

    curl -i http://127.0.0.1:8000/health/live
    curl -i http://127.0.0.1:8000/health/ready

Expected: HTTP 200 for both endpoints.
Readiness requires a working database connection.

## 3. Stop the application

Stop the application deployment:

    kubectl scale deployment/hr-assistant --replicas=0

Start it again using the start procedure above.

Do not stop shared Docker services or databases without checking
which other projects depend on them.

## 4. Deploy a new application version

1. Build and test the intended application image.
2. Give the new image a unique version tag.
3. Load the image into the kind cluster:

       kind load docker-image IMAGE_NAME:VERSION

4. Update the image in the deployment manifest.
5. Apply the deployment:

       kubectl apply -f k8s/deployment.yaml

6. Check rollout:

       kubectl rollout status deployment/hr-assistant
       kubectl get pods
       kubectl get deployment hr-assistant

7. Verify both health endpoints.

Replace IMAGE_NAME:VERSION with the actual image tag.
Do not deploy an untested image.

## 5. Rollback procedure

Before rollback:
- Identify the last known-good image.
- Verify that it is a distinct, available image.
- Confirm the deployment revision and image.

Inspect history:

    kubectl rollout history deployment/hr-assistant

If a distinct known-good revision has been verified, rollback with:

    kubectl rollout undo deployment/hr-assistant
    kubectl rollout status deployment/hr-assistant

Then verify the image, pods and health endpoints.

Day 35 rehearsal finding:
The available day32-v1 and day32-v2 tags were found to share
the same image ID. A rollback to a distinct known-good image
has therefore NOT been demonstrated. Do not claim rollback success
until a separate known-good image is available and tested.

## 6. Database backup and restore

Create a custom-format backup:

    docker exec day8-pgvector-db pg_dump -U raguser -d ragdb -Fc > BACKUP_FILE

Validate the archive:

    pg_restore --list BACKUP_FILE

Restore only into a fresh, isolated test database.
Never overwrite the working database during a rehearsal.

The Day 35 restore test is recorded in restore-log.md.
It restored 12 tables and verified the vector extension.

## 7. Incident handover and escalation

Escalation order:

1. Pilot operator / person reporting the incident.
2. Technical owner responsible for the application.
3. Engineering lead or mentor if the issue remains unresolved.

At handover, provide:
- Incident start time and affected service.
- User impact and error message.
- Request ID, if available.
- Relevant application and container logs.
- Health endpoint results.
- Recent deployment or configuration changes.
- Actions already attempted and their results.

Do not include passwords, API keys, tokens, personal HR records
or other secrets in incident messages.

### First checks by incident type

**Application unavailable**
- Check `kubectl get pods`.
- Check `kubectl get deployment hr-assistant`.
- Inspect `kubectl logs deployment/hr-assistant`.
- Check `/health/live`.

**Database unavailable**
- Check `docker ps --filter "name=day8-pgvector-db"`.
- Check database container logs.
- Check `/health/ready`.
- Escalate if database recovery is unsuccessful.

**Model unavailable**
- Check Ollama service availability and configured model.
- Check application logs and model gateway errors.
- Confirm whether fallback or budget controls are active.

**High cost or budget limit**
- Check configured daily budget and token limit.
- Review cost tracking and budget rejection logs.
- Do not bypass budget controls to restore service.

**Security or suspected data exposure**
- Stop affected access or use the approved kill switch
  if required by the incident procedure.
- Preserve relevant audit evidence.
- Escalate immediately to the technical owner.

## 8. Monitoring and controls

- Liveness endpoint: `/health/live`
- Readiness endpoint: `/health/ready`
- Jaeger UI: `http://127.0.0.1:16686`
- Review application logs and request IDs.
- Review model budget and token usage.
- Verify kill switch and circuit breaker configuration.

An automated alerting integration has not been verified in this
local rehearsal. Do not treat the Jaeger UI as an alerting system.

## 9. Environment limitations

- This is a local kind and Docker rehearsal.
- No Azure cloud deployment was performed.
- Production Entra SSO and live production integrations
  are not established by this runbook.
- Verify secrets, networking, model connectivity, alert routing,
  access controls and rollback before any live pilot.

## 10. Pilot readiness

Database backup and isolated restore: PASS.
Database and API health recovery rehearsal: PASS.
Distinct-image rollback rehearsal: BLOCKED.
Production cloud deployment: NOT PERFORMED.
Automated alert delivery: NOT VERIFIED.

A live pilot must not be declared production-ready until
the outstanding controls are tested and approved.
