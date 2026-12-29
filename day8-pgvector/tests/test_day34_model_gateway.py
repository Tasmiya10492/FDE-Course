"""Tests for the Day 34 central model gateway."""

from types import SimpleNamespace

import pytest
import src.kill_switch as kill_switch
import src.model_gateway as gateway
from src.budget_manager import BudgetExceededError, BudgetManager
from src.circuit_breaker import CircuitBreaker
from src.cost_tracker import CostTracker


class FakeModelClient:
    """Simulate Ollama responses without calling a real model."""

    def __init__(self, fail_models=None):
        self.fail_models = fail_models or []
        self.calls = []
        self.call_kwargs = []

    def chat(self, model, **kwargs):
        self.calls.append(model)
        self.call_kwargs.append(kwargs)

        if model in self.fail_models:
            raise RuntimeError(f"{model} is unavailable")

        return SimpleNamespace(
            model=model,
            prompt_eval_count=10,
            eval_count=5,
            message=SimpleNamespace(content="Test answer"),
        )


@pytest.fixture
def isolated_gateway(monkeypatch):
    """Give each test independent usage, budget, and circuit state."""
    tracker = CostTracker(
        input_cost_per_million="1",
        output_cost_per_million="2",
    )
    manager = BudgetManager(
        tracker=tracker,
        daily_cost_limit="1",
        daily_token_limit=1000,
    )

    monkeypatch.setattr(gateway, "cost_tracker", tracker)
    monkeypatch.setattr(gateway, "budget_manager", manager)
    monkeypatch.setattr(gateway, "MODEL_CIRCUIT_BREAKER", CircuitBreaker())

    return tracker, manager


def test_primary_model_success_records_usage(isolated_gateway):
    tracker, _ = isolated_gateway
    client = FakeModelClient()

    response, record = gateway.generate_chat(
        messages=[{"role": "user", "content": "Hello"}],
        user_id="api:employee",
        primary_model="primary-model",
        host="http://localhost:11434",
        client=client,
    )

    assert response.message.content == "Test answer"
    assert client.calls == ["primary-model"]
    assert client.call_kwargs[0]["keep_alive"] == "5m"
    assert record.model == "primary-model"
    assert record.input_tokens == 10
    assert record.output_tokens == 5
    assert record.total_tokens == 15
    assert len(tracker.get_records()) == 1


def test_fallback_model_is_used_when_primary_fails(isolated_gateway):
    tracker, _ = isolated_gateway
    client = FakeModelClient(fail_models=["primary-model"])

    response, record = gateway.generate_chat(
        messages=[{"role": "user", "content": "Hello"}],
        user_id="api:employee",
        primary_model="primary-model",
        fallback_model="fallback-model",
        host="http://localhost:11434",
        client=client,
    )

    assert response.message.content == "Test answer"
    assert client.calls == ["primary-model", "fallback-model"]
    assert record.model == "fallback-model"
    assert len(tracker.get_records()) == 1


def test_budget_exceeded_stops_request_before_model_call(isolated_gateway):
    tracker, _ = isolated_gateway
    gateway.budget_manager = BudgetManager(
        tracker=tracker,
        daily_cost_limit="1",
        daily_token_limit=1,
    )
    client = FakeModelClient()

    with pytest.raises(BudgetExceededError, match="token budget"):
        gateway.generate_chat(
            messages=[{"role": "user", "content": "Hello there"}],
            user_id="api:employee",
            primary_model="primary-model",
            host="http://localhost:11434",
            max_output_tokens=10,
            client=client,
        )

    assert client.calls == []
    assert tracker.get_records() == []


def test_one_users_budget_does_not_disable_ai_for_other_users(isolated_gateway, monkeypatch):
    """One user's exhausted budget must not disable AI for other users."""
    tracker, _ = isolated_gateway
    manager = BudgetManager(
        tracker=tracker,
        daily_cost_limit="1",
        daily_token_limit=20,
    )
    monkeypatch.setattr(gateway, "budget_manager", manager)

    previous_state = kill_switch.is_ai_enabled()
    kill_switch.set_ai_enabled(True)

    client = FakeModelClient()
    messages = [{"role": "user", "content": "Hello"}]

    try:
        # First request uses 15 actual tokens for this caller.
        gateway.generate_chat(
            messages=messages,
            user_id="api:employee-one",
            primary_model="primary-model",
            host="http://localhost:11434",
            max_output_tokens=10,
            client=client,
        )

        # The same caller now exceeds the projected daily token budget.
        with pytest.raises(BudgetExceededError):
            gateway.generate_chat(
                messages=messages,
                user_id="api:employee-one",
                primary_model="primary-model",
                host="http://localhost:11434",
                max_output_tokens=10,
                client=client,
            )

        # A different caller still has an independent budget.
        response, record = gateway.generate_chat(
            messages=messages,
            user_id="api:employee-two",
            primary_model="primary-model",
            host="http://localhost:11434",
            max_output_tokens=10,
            client=client,
        )

        assert response.message.content == "Test answer"
        assert record.model == "primary-model"
        assert kill_switch.is_ai_enabled() is True
        assert client.calls == [
            "primary-model",
            "primary-model",
        ]
    finally:
        kill_switch.set_ai_enabled(previous_state)


def test_simple_question_uses_smaller_model(isolated_gateway):
    """Short, straightforward questions should use the smaller model."""
    client = FakeModelClient()

    response, record = gateway.generate_chat(
        messages=[{"role": "user", "content": "What is leave policy?"}],
        user_id="api:employee",
        primary_model="qwen3.5:2b",
        simple_model="qwen2.5:0.5b",
        question="What is leave policy?",
        host="http://localhost:11434",
        client=client,
    )

    assert response.message.content == "Test answer"
    assert client.calls == ["qwen2.5:0.5b"]
    assert record.model == "qwen2.5:0.5b"


def test_complex_question_uses_primary_model(isolated_gateway):
    """Questions containing complexity markers should use the primary model."""
    client = FakeModelClient()

    _, record = gateway.generate_chat(
        messages=[{"role": "user", "content": "Explain the leave policy."}],
        user_id="api:employee",
        primary_model="qwen3.5:2b",
        simple_model="qwen2.5:0.5b",
        question="Explain the leave policy.",
        host="http://localhost:11434",
        client=client,
    )

    assert client.calls == ["qwen3.5:2b"]
    assert record.model == "qwen3.5:2b"


def test_empty_question_uses_primary_model(isolated_gateway):
    """Missing question text should safely default to the primary model."""
    client = FakeModelClient()

    _, record = gateway.generate_chat(
        messages=[{"role": "user", "content": "Hello"}],
        user_id="api:employee",
        primary_model="qwen3.5:2b",
        simple_model="qwen2.5:0.5b",
        question="",
        host="http://localhost:11434",
        client=client,
    )

    assert client.calls == ["qwen3.5:2b"]
    assert record.model == "qwen3.5:2b"


def test_smaller_model_failure_retries_primary_model(isolated_gateway):
    """A failed smaller model should retry with the primary model."""
    client = FakeModelClient(fail_models=["qwen2.5:0.5b"])

    _, record = gateway.generate_chat(
        messages=[{"role": "user", "content": "What is leave policy?"}],
        user_id="api:employee",
        primary_model="qwen3.5:2b",
        simple_model="qwen2.5:0.5b",
        question="What is leave policy?",
        host="http://localhost:11434",
        client=client,
    )

    assert client.calls == ["qwen2.5:0.5b", "qwen3.5:2b"]
    assert record.model == "qwen3.5:2b"
