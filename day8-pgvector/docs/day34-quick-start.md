# Day 34 — HR Policy RAG quick-start

## What this runs

A local FastAPI HR-policy assistant using PostgreSQL/pgvector and Ollama. The Day 34 gateway adds model selection, token and cost tracking, per-caller daily budget checks, and fallback handling.

## Prerequisites

- WSL/Linux, Docker Compose, uv, and Ollama.
- Python 3.14 or newer.
- Ollama available at http://localhost:11434.

## 1. Configure the environment

Copy `.env.example` to `.env`. Configure DATABASE_URL, OLLAMA_HOST, OLLAMA_MODEL, and OLLAMA_CHAT_MODEL. Generate separate strong EMPLOYEE_API_KEY and HR_API_KEY values. Keep `.env` private.

## 2. Start PostgreSQL

Run `docker compose up -d postgres` and then `docker compose ps`. Wait until the database is healthy.

## 3. Install dependencies and download models

Run `uv sync`.

Download the models with `ollama pull nomic-embed-text:latest`, `ollama pull qwen3.5:2b`, and `ollama pull qwen2.5:0.5b`.

## 4. Start the API

Start the FastAPI application:

`uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000`

In another terminal, check:

- `curl -i http://localhost:8000/health/live`
- `curl -i http://localhost:8000/health/ready`

Interactive API documentation: http://localhost:8000/docs

## 5. Day 34 model gateway

- Short, simple questions can use `qwen2.5:0.5b`; other questions use the primary model.
- Fallback is disabled by default.
- Daily budgets are checked before model calls. Exceeding a budget returns HTTP 429.
- Token usage uses Ollama-reported counts when available, otherwise estimates.
- Local Ollama cost is configured as zero; electricity and hardware costs are excluded.
- Usage tracking is in-memory and process-local. It resets on restart and is not shared across workers.
- Budget checks are not atomic reservations; concurrent requests can exceed a limit.
- The stable system prompt is separated from dynamic context. Actual prompt-cache savings have not been measured.

## 6. Run Day 34 tests

`PYTHONPATH="$PWD" uv run pytest -q tests/test_day34_cost_tracker.py tests/test_day34_budget_manager.py tests/test_day34_model_gateway.py tests/test_day34_batch_eval.py`

Expected: 31 tests pass.

## 7. Run the 100-question evaluation

`PYTHONPATH="$PWD" uv run python scripts/evaluate_day34_batch.py --input data/day34_answer_eval_100.json --output results/day34-100-question-evaluation.json`

See `results/day34-cost-report.md` and `results/day34-quality-assessment.md` for evaluation findings.

The 100-question run completed successfully, but successful model calls do not guarantee correct answers. Manual review found unsupported answers in 9 of the 20 expected-refusal cases. Further grounding and refusal improvements are needed before production use.

## Fresh database initialization

For a fresh database only, after PostgreSQL is running and healthy, apply the schema:

`docker exec -i day8-pgvector-db psql -v ON_ERROR_STOP=1 -U raguser -d ragdb < sql/schema.sql`

Then apply migrations in order:

`for file in sql/migrations/*.sql; do echo "Applying $file"; docker exec -i day8-pgvector-db psql -v ON_ERROR_STOP=1 -U raguser -d ragdb < "$file" || exit 1; done`

Do not run these initialization commands again against an existing database without first checking which migrations have already been applied.
