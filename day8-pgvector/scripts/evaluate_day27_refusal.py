"""Run deterministic refusal evaluation on the Day 27 dataset."""

import json
import logging
from pathlib import Path

from src.answer_eval import evaluate_refusal_dataset

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    """Load the labelled dataset and print refusal evaluation results."""
    dataset_path = Path("data/day27_answer_eval.json")
    dataset = json.loads(dataset_path.read_text())

    # Compare each answer with its expected refusal label.
    report = evaluate_refusal_dataset(dataset["questions"])

    logger.info("\nDay 27 Refusal Evaluation")
    logger.info("=" * 45)
    logger.info(f"Total examples: {report['total']}")
    logger.info(f"Correct: {report['correct']}")
    logger.info(f"Incorrect: {report['incorrect']}")
    logger.info(f"Compliance rate: {report['compliance_rate']:.2%}")

    logger.info("\nIndividual results:")
    for result in report["results"]:
        status = "PASS" if result["correct"] else "FAIL"
        logger.info(f"{result['id']}: {status}")


if __name__ == "__main__":
    main()
