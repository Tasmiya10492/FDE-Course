"""Tests for Day 29 emergency and execution controls."""

import pytest
from src.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
    CircuitState,
)
from src.kill_switch import (
    AIExecutionDisabledError,
    is_ai_enabled,
    require_ai_enabled,
    set_ai_enabled,
)
from src.quotas import AgentQuota, QuotaExceededError


@pytest.fixture(autouse=True)
def reset_kill_switch():
    """Restore the emergency switch after each test."""
    set_ai_enabled(True)
    yield
    set_ai_enabled(True)


def test_kill_switch_allows_execution_when_enabled():
    assert is_ai_enabled()
    require_ai_enabled()


def test_kill_switch_blocks_execution_when_disabled():
    set_ai_enabled(False)

    with pytest.raises(AIExecutionDisabledError):
        require_ai_enabled()


def test_kill_switch_can_be_reenabled():
    set_ai_enabled(False)
    set_ai_enabled(True)

    require_ai_enabled()


def test_step_quota_allows_configured_steps():
    quota = AgentQuota(max_steps=2)

    quota.consume_step()
    quota.consume_step()

    assert quota.steps == 2


def test_step_quota_blocks_excess_steps():
    quota = AgentQuota(max_steps=1)
    quota.consume_step()

    with pytest.raises(QuotaExceededError):
        quota.consume_step()


def test_tool_quota_blocks_excess_tool_calls():
    quota = AgentQuota(max_tool_calls=1)
    quota.consume_tool_call()

    with pytest.raises(QuotaExceededError):
        quota.consume_tool_call()


def test_circuit_breaker_opens_after_failure_threshold():
    breaker = CircuitBreaker(failure_threshold=2)

    def fail():
        raise RuntimeError("Model unavailable")

    for _ in range(2):
        with pytest.raises(RuntimeError):
            breaker.call(fail)

    assert breaker.state == CircuitState.OPEN

    with pytest.raises(CircuitOpenError):
        breaker.call(lambda: "should not run")


def test_circuit_breaker_closes_after_successful_recovery():
    now = [100.0]
    breaker = CircuitBreaker(
        failure_threshold=1,
        reset_timeout=10,
        clock=lambda: now[0],
    )

    with pytest.raises(RuntimeError):
        breaker.call(lambda: (_ for _ in ()).throw(RuntimeError("failure")))

    assert breaker.state == CircuitState.OPEN

    now[0] = 111.0
    assert breaker.call(lambda: "recovered") == "recovered"
    assert breaker.state == CircuitState.CLOSED
