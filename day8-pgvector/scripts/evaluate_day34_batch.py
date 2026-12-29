"""Run offline answer-generation evaluation with isolated cost accounting."""

import argparse
import json
import logging
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import src.model_gateway as gateway
from src.budget_manager import BudgetExceededError, BudgetManager
from src.config import get_settings
from src.cost_tracker import CostTracker

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "day27_answer_eval.json"
logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are an HR policy assistant. Answer using only the supplied policy "
    "context. If the context does not support an answer, clearly say that "
    "you do not know based on the available HR policy information. "
    "Do not invent policy details."
)


def load_dataset(path: Path) -> list[dict]:
    """Load and validate the offline answer evaluation dataset."""
    data = json.loads(path.read_text(encoding="utf-8"))
    questions = data["questions"]

    required = {
        "id",
        "question",
        "context",
        "answer",
        "human_grounded",
        "human_should_refuse",
    }

    for item in questions:
        missing = required - item.keys()
        if missing:
            raise ValueError(
                f"Question {item.get('id', '<unknown>')} is missing: {sorted(missing)}"
            )

    return questions


def build_messages(item: dict) -> list[dict]:
    """Keep instructions stable and provide question-specific context."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (f"Policy context:\n{item['context']}\n\nQuestion: {item['question']}"),
        },
    ]


def run_batch(
    questions: list[dict],
    client,
    tracker: CostTracker,
    manager: BudgetManager,
    settings,
) -> dict:
    """Generate answers sequentially and collect per-question usage."""
    previous_tracker = gateway.cost_tracker
    previous_manager = gateway.budget_manager

    gateway.cost_tracker = tracker
    gateway.budget_manager = manager

    results = []

    try:
        for item in questions:
            started = time.perf_counter()

            try:
                response, record = gateway.generate_chat(
                    messages=build_messages(item),
                    user_id="day34-offline-evaluation",
                    primary_model=settings.ollama_chat_model,
                    simple_model=settings.ollama_simple_chat_model,
                    host=settings.ollama_host,
                    client=client,
                    question=item["question"],
                    max_output_tokens=256,
                )

                results.append(
                    {
                        "id": item["id"],
                        "question": item["question"],
                        "reference_answer": item["answer"],
                        "generated_answer": response.message.content,
                        "human_grounded": item["human_grounded"],
                        "human_should_refuse": item["human_should_refuse"],
                        "model": record.model,
                        "input_tokens": record.input_tokens,
                        "output_tokens": record.output_tokens,
                        "total_tokens": record.total_tokens,
                        "input_cost": str(record.input_cost),
                        "output_cost": str(record.output_cost),
                        "total_cost": str(record.total_cost),
                        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                        "status": "success",
                    }
                )

            except Exception as exc:
                results.append(
                    {
                        "id": item["id"],
                        "question": item["question"],
                        "human_grounded": item["human_grounded"],
                        "human_should_refuse": item["human_should_refuse"],
                        "status": (
                            "budget_exceeded" if isinstance(exc, BudgetExceededError) else "error"
                        ),
                        "error": str(exc),
                        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                    }
                )
                logger.warning("Question %s failed: %s", item["id"], exc)

    finally:
        gateway.cost_tracker = previous_tracker
        gateway.budget_manager = previous_manager

    successful = [item for item in results if item["status"] == "success"]
    refused_expected = sum(item["human_should_refuse"] for item in results)
    grounded_expected = sum(item["human_grounded"] for item in results)

    total_tokens = sum(item.get("total_tokens", 0) for item in successful)
    total_cost = sum(
        (Decimal(item.get("total_cost", "0")) for item in successful),
        Decimal("0"),
    )

    return {
        "evaluation": "Day 34 offline answer-generation batch",
        "dataset": (
            str(questions[0].get("dataset", "custom dataset")) if questions else "empty dataset"
        ),
        "generated_at": datetime.now(UTC).isoformat(),
        "total_questions": len(questions),
        "successful": len(successful),
        "failed": len(results) - len(successful),
        "expected_grounded": grounded_expected,
        "expected_refusals": refused_expected,
        "total_input_tokens": sum(item.get("input_tokens", 0) for item in successful),
        "total_output_tokens": sum(item.get("output_tokens", 0) for item in successful),
        "total_tokens": total_tokens,
        "total_estimated_cost": str(total_cost),
        "average_cost_per_successful_answer": str(
            total_cost / len(successful) if successful else Decimal("0")
        ),
        "pricing_note": (
            "Costs are estimates using configured token rates. "
            "Default local Ollama rates are zero; this excludes compute "
            "and electricity costs."
        ),
        "quality_note": (
            "Generated answers are saved alongside human reference labels. "
            "This script does not automatically judge semantic correctness."
        ),
        "questions": results,
    }


def main() -> None:
    """Run the batch and save JSON results."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="results/day34-batch-evaluation.json",
    )
    parser.add_argument("--input", default="data/day27_answer_eval.json")
    parser.add_argument("--input-rate", default="0")
    parser.add_argument("--output-rate", default="0")
    parser.add_argument("--daily-token-limit", type=int, default=1_000_000)
    parser.add_argument("--daily-cost-limit", default="1000")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    settings = get_settings()
    tracker = CostTracker(
        input_cost_per_million=args.input_rate,
        output_cost_per_million=args.output_rate,
    )
    manager = BudgetManager(
        tracker=tracker,
        daily_token_limit=args.daily_token_limit,
        daily_cost_limit=args.daily_cost_limit,
    )

    input_path = Path(args.input)
    if not input_path.is_absolute():
        input_path = PROJECT_ROOT / input_path
    questions = load_dataset(input_path)
    client = gateway.ollama.Client(host=settings.ollama_host)

    report = run_batch(questions, client, tracker, manager, settings)

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = PROJECT_ROOT / output_path

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    logger.info("Day 34 batch evaluation completed.")
    logger.info("Questions: %s", report["total_questions"])
    logger.info("Successful: %s", report["successful"])
    logger.info("Failed: %s", report["failed"])
    logger.info("Total tokens: %s", report["total_tokens"])
    logger.info("Estimated cost: %s", report["total_estimated_cost"])
    logger.info("Results: %s", output_path)


if __name__ == "__main__":
    main()
