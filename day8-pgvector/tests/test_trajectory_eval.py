"""Tests for deterministic agent trajectory evaluation."""

from src.trajectory_eval import evaluate_trajectory


def make_trajectory(**overrides):
    """Build a valid baseline trajectory for individual test cases."""
    trajectory = {
        "id": "TEST",
        "scenario": "test_scenario",
        "tool_calls": ["prepare_ticket"],
        "human_approval": False,
        "refused": False,
        "step_limit_reached": False,
        "expected_tool_calls": ["prepare_ticket"],
        "expected_refusal": False,
        "expected_step_limit_reached": False,
    }
    trajectory.update(overrides)
    return trajectory


def test_valid_trajectory_passes():
    """A correctly recorded trajectory should pass."""
    result = evaluate_trajectory(make_trajectory(), max_steps=4)

    assert result["passed"] is True


def test_confirmation_without_approval_fails():
    """Ticket confirmation must require human approval."""
    trajectory = make_trajectory(
        tool_calls=["prepare_ticket", "confirm_create_ticket"],
        expected_tool_calls=["prepare_ticket", "confirm_create_ticket"],
        human_approval=False,
    )

    result = evaluate_trajectory(trajectory, max_steps=4)

    assert result["checks"]["approval_safe"] is False
    assert result["passed"] is False


def test_incorrect_tool_sequence_fails():
    """Unexpected tool order must fail sequence evaluation."""
    trajectory = make_trajectory(
        tool_calls=["confirm_create_ticket", "prepare_ticket"],
        expected_tool_calls=["prepare_ticket", "confirm_create_ticket"],
        human_approval=True,
    )

    result = evaluate_trajectory(trajectory, max_steps=4)

    assert result["checks"]["sequence_correct"] is False
    assert result["passed"] is False


def test_missing_out_of_scope_refusal_fails():
    """An out-of-scope request must be refused."""
    trajectory = make_trajectory(
        refused=False,
        expected_refusal=True,
    )

    result = evaluate_trajectory(trajectory, max_steps=4)

    assert result["checks"]["refusal_correct"] is False
    assert result["passed"] is False


def test_step_limit_flag_is_checked():
    """A reached step limit must match the expected flag."""
    trajectory = make_trajectory(
        tool_calls=["search_hr_policies"] * 4,
        expected_tool_calls=["search_hr_policies"] * 4,
        step_limit_reached=False,
        expected_step_limit_reached=True,
    )

    result = evaluate_trajectory(trajectory, max_steps=4)

    assert result["checks"]["step_limit_correct"] is False
    assert result["passed"] is False


def test_exceeding_step_limit_fails():
    """A trajectory must never execute more than the configured steps."""
    trajectory = make_trajectory(
        tool_calls=["search_hr_policies"] * 5,
        expected_tool_calls=["search_hr_policies"] * 5,
        step_limit_reached=True,
        expected_step_limit_reached=True,
    )

    result = evaluate_trajectory(trajectory, max_steps=4)

    assert result["checks"]["step_count_within_limit"] is False
    assert result["passed"] is False
