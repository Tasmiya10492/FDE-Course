import argparse
import json
import logging
import time
from pathlib import Path

from src.retrieval import search_similar

# Keep Day 26 evaluation outputs separate from the Day 9 results.
DATASET_PATH = Path("data/day26_golden_set.json")
logger = logging.getLogger(__name__)


def evaluate_question(question_data, tenant_id, user_roles, limit):
    """Retrieve the expected evidence and record its rank and response time."""
    start_time = time.perf_counter()

    results = search_similar(
        question=question_data["question"],
        tenant_id=tenant_id,
        user_roles=user_roles,
        limit=limit,
    )

    latency_ms = (time.perf_counter() - start_time) * 1000
    expected_ids = set(question_data["expected_chunk_ids"])

    # Find the first rank containing any expected chunk.
    first_match_rank = next(
        (rank for rank, result in enumerate(results, start=1) if result["id"] in expected_ids),
        None,
    )

    return {
        "id": question_data["id"],
        "question": question_data["question"],
        "answerable": question_data["answerable"],
        "expected_chunk_ids": sorted(expected_ids),
        "retrieved": [
            {
                "id": result["id"],
                "source": result["source"],
                "distance": float(result["distance"]),
            }
            for result in results
        ],
        "first_match_rank": first_match_rank,
        "latency_ms": round(latency_ms, 2),
    }


def main():
    """Run the golden set and calculate Recall@K and MRR@5."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="results/day26_before.json",
        help="Path where evaluation results will be saved.",
    )
    args = parser.parse_args()

    golden_set = json.loads(DATASET_PATH.read_text())
    tenant_id = golden_set["tenant_id"]
    user_roles = golden_set["user_roles"]
    limit = golden_set["retrieval_limit"]

    question_results = [
        evaluate_question(question, tenant_id, user_roles, limit)
        for question in golden_set["questions"]
    ]

    # Only answerable questions count toward retrieval relevance metrics.
    answerable = [item for item in question_results if item["answerable"]]
    total_answerable = len(answerable)

    metrics = {}
    for k in (1, 3, 5):
        hits = sum(
            item["first_match_rank"] is not None and item["first_match_rank"] <= k
            for item in answerable
        )
        metrics[f"recall_at_{k}"] = round(hits / total_answerable, 4)

    reciprocal_ranks = [
        1 / item["first_match_rank"]
        if item["first_match_rank"] is not None and item["first_match_rank"] <= limit
        else 0
        for item in answerable
    ]
    metrics[f"mrr_at_{limit}"] = round(sum(reciprocal_ranks) / total_answerable, 4)

    output = {
        "dataset": str(DATASET_PATH),
        "tenant_id": tenant_id,
        "user_roles": user_roles,
        "retrieval_limit": limit,
        "total_questions": len(question_results),
        "answerable_questions": total_answerable,
        "unanswerable_questions": len(question_results) - total_answerable,
        "metrics": metrics,
        "questions": question_results,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2) + "\n")

    logger.info("Day 26 baseline evaluation completed.")
    logger.info("Questions evaluated: %s", len(question_results))
    logger.info("Answerable questions: %s", total_answerable)
    logger.info("Unanswerable questions: %s", len(question_results) - total_answerable)
    for name, value in metrics.items():
        logger.info("%s: %.4f (%.2f%%)", name, value, value * 100)
    logger.info("Results saved to: %s", output_path)


if __name__ == "__main__":
    main()
