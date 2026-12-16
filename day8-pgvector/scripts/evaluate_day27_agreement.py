"""Compare recorded LLM judge decisions against reviewed human labels."""

import json
import logging
from pathlib import Path
from typing import Any

DATASET_PATH = Path("data/day27_answer_eval.json")
OUTPUT_PATH = Path("results/day27_agreement.json")

JUDGE_FILES = {
    "v1": Path("results/day27_judge_v1.json"),
    "v2": Path("results/day27_judge_v2.json"),
    "v3": Path("results/day27_judge_v3.json"),
    "v4": Path("results/day27_judge_recorded.json"),
}

DIMENSIONS = ("grounded", "should_refuse")


def calculate_agreement(
    human_labels: dict[str, bool],
    judge_labels: dict[str, bool],
) -> dict[str, Any]:
    """Calculate accuracy and confusion counts for one evaluation dimension."""
    true_positive = true_negative = false_positive = false_negative = 0

    for example_id, human_value in human_labels.items():
        judge_value = judge_labels[example_id]

        if human_value and judge_value:
            true_positive += 1
        elif not human_value and not judge_value:
            true_negative += 1
        elif not human_value and judge_value:
            false_positive += 1
        else:
            false_negative += 1

    total = len(human_labels)
    correct = true_positive + true_negative

    return {
        "correct": correct,
        "total": total,
        "agreement_rate": round(correct / total, 4) if total else 0,
        "confusion_matrix": {
            "true_positive": true_positive,
            "true_negative": true_negative,
            "false_positive": false_positive,
            "false_negative": false_negative,
        },
    }


def main() -> None:
    """Compare all recorded judge versions against the reviewed human labels."""
    dataset = json.loads(DATASET_PATH.read_text())
    questions = dataset["questions"]

    human_by_id = {
        item["id"]: {
            "grounded": item["human_grounded"],
            "should_refuse": item["human_should_refuse"],
        }
        for item in questions
    }

    if len(human_by_id) != len(questions):
        raise ValueError("Duplicate example IDs found in the human-labelled dataset.")

    report: dict[str, Any] = {
        "dataset": "Day 27 HR answer evaluation",
        "human_labels_reviewed": True,
        "human_label_count": len(human_by_id),
        "versions": {},
    }

    for version, path in JUDGE_FILES.items():
        recorded = json.loads(path.read_text())
        judge_results = recorded["results"]

        judge_by_id = {item["id"]: item["judge"] for item in judge_results}

        if len(judge_by_id) != len(judge_results):
            raise ValueError(f"Duplicate judge IDs found in {version}.")

        if set(judge_by_id) != set(human_by_id):
            raise ValueError(f"Human/judge example IDs do not match for {version}.")

        version_report: dict[str, Any] = {}
        combined_correct = 0

        for dimension in DIMENSIONS:
            human_labels = {
                example_id: labels[dimension] for example_id, labels in human_by_id.items()
            }
            judge_labels = {
                example_id: labels[dimension] for example_id, labels in judge_by_id.items()
            }

            metrics = calculate_agreement(human_labels, judge_labels)
            version_report[dimension] = metrics
            combined_correct += metrics["correct"]

        combined_total = len(human_by_id) * len(DIMENSIONS)
        version_report["combined"] = {
            "correct": combined_correct,
            "total": combined_total,
            "agreement_rate": round(combined_correct / combined_total, 4),
        }

        report["versions"][version] = version_report

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(report, indent=2) + "\n")

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger(__name__)

    logger.info("Day 27 human-versus-judge agreement")
    logger.info("Reviewed human labels: %s", len(human_by_id))
    logger.info(
        "%-10s %-18s %-18s %-18s",
        "Version",
        "Grounded",
        "Refusal",
        "Combined",
    )

    for version, metrics in report["versions"].items():
        grounded = metrics["grounded"]
        refusal = metrics["should_refuse"]
        combined = metrics["combined"]

        logger.info(
            "%-10s %-18s %-18s %-18s",
            version,
            f"{grounded['correct']}/{grounded['total']} ({grounded['agreement_rate']:.1%})",
            f"{refusal['correct']}/{refusal['total']} ({refusal['agreement_rate']:.1%})",
            f"{combined['correct']}/{combined['total']} ({combined['agreement_rate']:.1%})",
        )

    logger.info("Saved agreement report: %s", OUTPUT_PATH)


if __name__ == "__main__":
    main()
