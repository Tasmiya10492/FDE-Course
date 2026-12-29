# Day 34 — HR Policy RAG FAQ

## 1. What does the model gateway do?

The model gateway provides a central path for chat model calls. It selects a model, checks daily budgets, tracks token usage and cost, and handles configured fallback behavior.

## 2. How does model selection work?

Short, simple questions can use the smaller `qwen2.5:0.5b` model. More complex questions use the primary `qwen3.5:2b` model. Selection uses a lightweight heuristic, not a semantic classifier.

## 3. What happens when a user exceeds their daily budget?

The budget manager blocks the model call. The API returns HTTP 429 to indicate that the request exceeded its allowed budget.

## 4. Does one user's exhausted budget disable AI for everyone?

No. Budgets are tracked per caller. One caller reaching their limit does not activate the global kill switch or prevent other callers from using the service within their own limits.

## 5. Are token counts and costs exact?

Ollama-reported token counts are used when available. Estimates are used otherwise. Local Ollama pricing is configured as zero, so the reported model cost excludes electricity, hardware, and infrastructure expenses.

## 6. Are budgets persistent across restarts?

No. The current tracker is in-memory and process-local. Usage data resets when the application restarts and is not shared between multiple workers.

## 7. Is fallback enabled by default?

No. The fallback model setting is empty by default. Configure a fallback model explicitly if fallback behavior is required.

## 8. Does the application provide prompt caching?

The stable system prompt is separated from dynamic context and questions. However, actual prompt-cache hits, savings, and performance improvements have not been measured. Ollama keep-alive keeps a model resident; it does not prove prompt caching.

## 9. What does the 100-question evaluation prove?

The evaluation completed 100 model calls successfully. However, successful execution does not establish answer correctness. Manual review found that 9 of the 20 expected-refusal cases contained unsupported answers. The 80 expected-grounded answers have not all received a complete formal quality score.

## 10. What is needed before production deployment?

Important improvements include:
- Persistent, shared usage and budget storage.
- Atomic budget reservations for concurrent requests.
- Explicitly configured and tested fallback behavior.
- Stronger grounding and refusal validation.
- Broader human review of evaluation results.
- Real pricing and prompt-cache telemetry if hosted models are introduced.
- Secure secret management, monitoring, and operational alerts.
