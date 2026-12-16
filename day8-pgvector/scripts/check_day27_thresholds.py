"""Check recorded Day 27 evaluation reports against CI thresholds."""

import json
import logging
from pathlib import Path

from src.day27_thresholds import check_day27_thresholds

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

# Load the recorded judge agreement and trajectory reports.
agreement = json.loads(Path("results/day27_agreement.json").read_text())
trajectories = json.loads(Path("results/day27_trajectory_eval.json").read_text())

errors = check_day27_thresholds(agreement, trajectories)

if errors:
    for error in errors:
        logger.error("FAIL: %s", error)
    raise SystemExit(1)

logger.info("Day 27 CI threshold validation: PASS")
logger.info(
    "Groundedness agreement: %.1f%%",
    agreement["versions"]["v4"]["grounded"]["agreement_rate"] * 100,
)
logger.info(
    "Refusal agreement: %.1f%%",
    agreement["versions"]["v4"]["should_refuse"]["agreement_rate"] * 100,
)
logger.info(
    "Trajectory pass rate: %.1f%%",
    trajectories["pass_rate"] * 100,
)
