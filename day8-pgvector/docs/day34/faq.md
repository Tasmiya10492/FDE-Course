# HR RAG - AI Cost Control FAQ

## 1. How does the application track model usage?

The cost tracker records input tokens, output tokens, total
tokens, model name, caller ID, request ID, and estimated cost
for each successful model request.

## 2. How are model costs calculated?

Input and output tokens are multiplied by their configured
per-million-token rates. The resulting costs are recorded
separately and combined into a total estimated cost.

## 3. What happens when a caller reaches the daily budget?

The budget manager checks projected usage before model
invocation. If the request would exceed the caller's limit,
it raises BudgetExceededError. The API responds with HTTP 429.

## 4. Does one caller exhausting their budget disable AI for everyone?

No. Budgets are isolated by caller ID. Another caller with
remaining budget can continue using AI. Global AI shutdown
is handled separately by the kill switch.

## 5. How does the gateway choose a model?

The current gateway uses a starter complexity heuristic.
Short questions without configured complexity markers may
use the smaller model. Other questions use the primary model.

## 6. What happens if the primary model fails?

If a fallback model is configured, the gateway can attempt
the fallback. If no fallback is configured or the fallback
also fails, the request fails and the error is recorded.

## 7. Does prompt caching reduce the cost?

A stable system prompt is separated from dynamic question
content, which makes the prompt structure more reusable.
Ollama keep-alive keeps a model loaded for a configured
period. Neither behavior proves that prompt tokens were
cached or that token billing was reduced.

Actual prompt caching requires provider or runtime support
and measurable cache-hit information.

## 8. Where are usage records stored?

The current CostTracker stores records in memory. Records
are process-local and are lost when the application restarts.
Production deployments should use persistent shared storage
such as PostgreSQL or Redis.

## 9. How can operators disable AI or roll back model routing?

Operators can use the global AI kill switch for emergency
shutdown. For routing rollback, restore the previous primary
model configuration and disable simple-model routing.
Then restart or redeploy and verify health and logs.

## 10. Is the current budget implementation production-ready?

It is a learning implementation. Production requires atomic
budget reservations to prevent concurrent requests from
exceeding a limit, persistent shared accounting, real pricing
configuration, monitoring, and operational testing.
