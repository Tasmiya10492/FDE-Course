# HR RAG - AI Cost Control Quick-Start

## Purpose

This guide explains how to configure and operate the model gateway,
daily usage budgets, model routing, and cost tracking.

## 1. Configuration

Configure the following environment settings:

| Setting | Purpose |
|---|---|
| OLLAMA_HOST | Ollama server address |
| OLLAMA_CHAT_MODEL | Primary chat model |
| OLLAMA_SIMPLE_CHAT_MODEL | Smaller model for simple questions |
| DAILY_MODEL_TOKEN_LIMIT | Maximum daily tokens per caller |
| DAILY_MODEL_COST_LIMIT | Maximum daily estimated cost per caller |

Use environment-specific values. Do not commit credentials
or production secrets.

## 2. Start the application

Start PostgreSQL and Ollama using the project's normal
development startup procedure.

Then start the FastAPI application using the existing
project instructions.

Check the health endpoints:

- GET /health/live
- GET /health/ready

The readiness endpoint should confirm database connectivity.

## 3. How model routing works

The central model gateway selects a model based on the
configured complexity heuristic.

- Short, simple questions may use the smaller model.
- Questions containing configured complexity markers use
  the primary model.
- A configured fallback model can be used when the primary
  model fails.

This heuristic is an initial routing strategy, not a
guarantee of semantic complexity detection.

## 4. How budget enforcement works

Before making a model request, the gateway estimates
input and output token usage and checks the caller's
remaining daily budget.

If the projected usage exceeds the configured limit,
the request is rejected before model invocation.

The API returns HTTP 429 for a budget-exceeded request.

Each caller has an independent budget. One caller reaching
their limit does not globally disable AI for other callers.

## 5. Monitoring usage

Review the cost tracker records for:

- Caller ID
- Model name
- Input tokens
- Output tokens
- Total tokens
- Estimated input and output costs
- Request ID and usage date

The current tracker is in-memory and process-local.
Its records are lost on restart and are not shared across
multiple application workers.

## 6. How to stop AI usage

Use the application's AI kill switch when AI must be
disabled globally for operational or safety reasons.

Budget exhaustion is different: it blocks only the caller
whose budget is exhausted.

Do not use a caller's budget exhaustion as a global
kill-switch mechanism.

## 7. Rollback and recovery

If model routing causes quality or availability problems:

1. Restore the previous primary-model configuration.
2. Disable smaller-model routing by setting the simple
   model configuration to an empty value.
3. Restart or redeploy using the project's normal process.
4. Verify health endpoints and run relevant tests.
5. Review logs and cost records before re-enabling routing.

Keep the previous known-good configuration available
for rollback.

## 8. Production considerations

Before production use:

- Move usage records to persistent shared storage.
- Use atomic budget reservations for concurrent requests.
- Configure real provider pricing where applicable.
- Monitor latency, errors, token usage, and answer quality.
- Test fallback and kill-switch behavior.
- Validate grounding and refusal behavior for every model.

## Local evaluation reference

The Day 34 local batch evaluated 100 questions:
100 successful generations and 19,965 total tokens
(16,847 input and 3,118 output). Configured local
Ollama inference cost was zero.

Successful generation does not guarantee answer quality.
The preliminary refusal review found 11 of 20 expected
refusals appropriate; 9 require further quality review.

See results/day34-cost-report.md and
results/day34-quality-assessment.md for the reports.
