# Day 33 - Observability Report

## 1. Jaeger and LangSmith Comparison

| Area | Jaeger | LangSmith |
|---|---|---|
| Main purpose | Distributed tracing across application services | LLM and agent tracing |
| Deployment | Locally hosted in Docker | Hosted cloud service |
| Tracing used | OpenTelemetry | LangChain/LangGraph integration |
| Visibility | Request, retrieval and model spans | Agent, LLM and tool execution |
| Data consideration | Local traces stored in memory in this lab | Traces sent to LangSmith cloud |
| Best use | Application-level observability | Agent and LLM debugging |

## 2. Lab Evidence

### Jaeger
- Service: hr-policy-assistant
- Real FastAPI /ask request successfully traced.
- Retrieval and Ollama model spans verified.
- Model: qwen3.5:2b
- Input tokens: 990
- Output tokens: 224
- Trace contained 7 spans.

### LangSmith
- Project: day33-hr-agent
- Day 12 LangGraph synthetic-data demo executed.
- LangGraph, llm_call, should_continue and tool_node runs visible.
- search_docs tool execution verified.
- One successful trace observed.

## 3. Dashboard / Report

The SLI targets and alert thresholds are documented in:
docs/day33-sli-table.md

These are proposed targets, not measured production metrics.

## 4. Langfuse

Langfuse is an open-source, self-hostable LLM observability platform.
Its self-hosted deployment requires PostgreSQL, ClickHouse, Redis and blob storage.
It is comparatively heavy for this laptop lab.

## 5. Privacy and Security

- Do not record raw prompts or personal information in trace attributes.
- Use synthetic or public data for hosted tracing.
- Protect API keys and credentials.
- Apply redaction before recording sensitive information.
