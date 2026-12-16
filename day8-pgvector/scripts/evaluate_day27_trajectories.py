"""Run deterministic evaluation on recorded Day 27 agent trajectories."""

import json
import logging
from pathlib import Path

from src.trajectory_eval import evaluate_trajectory_dataset

INPUT_PATH = Path("data/day27_trajectory_eval.json")
OUTPUT_PATH = Path("results/day27_trajectory_eval.json")


def main() -> None:
    """Load recorded trajectories, evaluate them, and save the report."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger(__name__)

    dataset = json.loads(INPUT_PATH.read_text())

    report = evaluate_trajectory_dataset(
        trajectories=dataset["trajectories"],
        max_steps=dataset["max_steps"],
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(report, indent=2) + "\n")

    logger.info("Day 27 Agent Trajectory Evaluation")
    logger.info("Total scenarios: %s", report["total"])
    logger.info("Passed: %s", report["passed"])
    logger.info("Failed: %s", report["failed"])
    logger.info("Pass rate: %.1f%%", report["pass_rate"] * 100)

    for result in report["results"]:
        status = "PASS" if result["passed"] else "FAIL"
        logger.info("%s: %s", result["id"], status)

    logger.info("Saved report: %s", OUTPUT_PATH)


if __name__ == "__main__":
    main()
