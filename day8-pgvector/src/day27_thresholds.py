"""Validate recorded Day 27 evaluation results against CI thresholds."""

MIN_AGREEMENT = 0.90
MIN_TRAJECTORY_PASS_RATE = 1.0
MIN_HUMAN_LABELS = 15


def check_day27_thresholds(
    agreement: dict,
    trajectories: dict,
) -> list[str]:
    """Return validation errors when Day 27 evaluation thresholds are missed."""
    errors = []

    if not agreement.get("human_labels_reviewed"):
        errors.append("Human labels have not been reviewed.")

    if agreement.get("human_label_count", 0) < MIN_HUMAN_LABELS:
        errors.append("Fewer than 15 human-reviewed labels are available.")

    versions = agreement.get("versions", {})
    final_version = versions.get("v4")

    if final_version is None:
        errors.append("Recorded judge version v4 is missing.")
    else:
        for metric in ("grounded", "should_refuse"):
            rate = final_version.get(metric, {}).get("agreement_rate", 0)
            if rate < MIN_AGREEMENT:
                errors.append(
                    f"{metric} agreement {rate:.1%} is below the {MIN_AGREEMENT:.0%} threshold."
                )

    total = trajectories.get("total", 0)
    pass_rate = trajectories.get("pass_rate", 0)

    if total == 0:
        errors.append("No trajectory scenarios were evaluated.")
    elif pass_rate < MIN_TRAJECTORY_PASS_RATE:
        errors.append(
            f"Trajectory pass rate {pass_rate:.1%} is below "
            f"the {MIN_TRAJECTORY_PASS_RATE:.0%} threshold."
        )

    return errors
