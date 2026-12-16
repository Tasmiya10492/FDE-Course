"""Tests for Day 27 CI evaluation thresholds."""

from src.day27_thresholds import check_day27_thresholds


def valid_reports():
    """Return sample reports that meet every CI threshold."""
    agreement = {
        "human_labels_reviewed": True,
        "human_label_count": 15,
        "versions": {
            "v4": {
                "grounded": {"agreement_rate": 1.0},
                "should_refuse": {"agreement_rate": 1.0},
            }
        },
    }
    trajectories = {
        "total": 4,
        "passed": 4,
        "failed": 0,
        "pass_rate": 1.0,
    }
    return agreement, trajectories


def test_valid_reports_pass():
    agreement, trajectories = valid_reports()
    assert check_day27_thresholds(agreement, trajectories) == []


def test_low_groundedness_agreement_fails():
    agreement, trajectories = valid_reports()
    agreement["versions"]["v4"]["grounded"]["agreement_rate"] = 0.80

    errors = check_day27_thresholds(agreement, trajectories)

    assert any("grounded agreement" in error for error in errors)


def test_low_refusal_agreement_fails():
    agreement, trajectories = valid_reports()
    agreement["versions"]["v4"]["should_refuse"]["agreement_rate"] = 0.80

    errors = check_day27_thresholds(agreement, trajectories)

    assert any("should_refuse agreement" in error for error in errors)


def test_incomplete_trajectory_pass_rate_fails():
    agreement, trajectories = valid_reports()
    trajectories["pass_rate"] = 0.75

    errors = check_day27_thresholds(agreement, trajectories)

    assert any("Trajectory pass rate" in error for error in errors)


def test_unreviewed_human_labels_fail():
    agreement, trajectories = valid_reports()
    agreement["human_labels_reviewed"] = False

    errors = check_day27_thresholds(agreement, trajectories)

    assert any("not been reviewed" in error for error in errors)


def test_missing_judge_version_fails():
    agreement, trajectories = valid_reports()
    agreement["versions"] = {}

    errors = check_day27_thresholds(agreement, trajectories)

    assert any("version v4 is missing" in error for error in errors)
