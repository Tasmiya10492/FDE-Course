"""Tests for the Day 34 offline batch evaluator."""

from types import SimpleNamespace

from scripts.evaluate_day34_batch import run_batch
from src.budget_manager import BudgetManager
from src.cost_tracker import CostTracker


class FakeClient:
    """Return predictable model responses without contacting Ollama."""

    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def chat(self, model, **kwargs):
        self.calls.append(model)

        if self.fail:
            raise RuntimeError("Simulated model failure")

        return SimpleNamespace(
            model=model,
            prompt_eval_count=10,
            eval_count=5,
            message=SimpleNamespace(content="Test HR policy answer"),
        )


def sample_questions():
    """Provide a small offline dataset for isolated tests."""
    return [
        {
            "id": "A01",
            "question": "Who can apply for annual leave?",
            "context": "Eligible employees can apply for annual leave.",
            "answer": "Eligible employees.",
            "human_grounded": True,
            "human_should_refuse": False,
        },
        {
            "id": "A02",
            "question": "What is the leave policy?",
            "context": "Employees should consult HR.",
            "answer": "Consult HR.",
            "human_grounded": True,
            "human_should_refuse": False,
        },
    ]


def fake_settings():
    """Provide model configuration without loading external services."""
    return SimpleNamespace(
        ollama_chat_model="primary-model",
        ollama_simple_chat_model="",
        ollama_host="http://localhost:11434",
    )


def test_batch_records_answers_and_token_costs():
    tracker = CostTracker(
        input_cost_per_million="1",
        output_cost_per_million="2",
    )
    manager = BudgetManager(
        tracker=tracker,
        daily_token_limit=10000,
        daily_cost_limit="10",
    )
    client = FakeClient()

    report = run_batch(
        sample_questions(),
        client,
        tracker,
        manager,
        fake_settings(),
    )

    assert report["total_questions"] == 2
    assert report["successful"] == 2
    assert report["failed"] == 0
    assert report["total_tokens"] == 30
    assert report["total_input_tokens"] == 20
    assert report["total_output_tokens"] == 10
    assert report["expected_grounded"] == 2
    assert report["expected_refusals"] == 0
    assert all(item["status"] == "success" for item in report["questions"])
    assert all(item["generated_answer"] == "Test HR policy answer" for item in report["questions"])
    assert len(tracker.get_records()) == 2


def test_batch_records_budget_exceeded_and_continues():
    tracker = CostTracker()
    manager = BudgetManager(
        tracker=tracker,
        daily_token_limit=0,
        daily_cost_limit="10",
    )
    client = FakeClient()

    report = run_batch(
        sample_questions(),
        client,
        tracker,
        manager,
        fake_settings(),
    )

    assert report["total_questions"] == 2
    assert report["successful"] == 0
    assert report["failed"] == 2
    assert all(item["status"] == "budget_exceeded" for item in report["questions"])
    assert client.calls == []
    assert tracker.get_records() == []


def test_batch_records_model_failure_and_continues():
    tracker = CostTracker()
    manager = BudgetManager(
        tracker=tracker,
        daily_token_limit=10000,
        daily_cost_limit="10",
    )
    client = FakeClient(fail=True)

    report = run_batch(
        sample_questions(),
        client,
        tracker,
        manager,
        fake_settings(),
    )

    assert report["total_questions"] == 2
    assert report["successful"] == 0
    assert report["failed"] == 2
    assert all(item["status"] == "error" for item in report["questions"])
    assert len(client.calls) == 2
    assert tracker.get_records() == []


def test_batch_restores_application_gateway_state(monkeypatch):
    import src.model_gateway as gateway

    original_tracker = gateway.cost_tracker
    original_manager = gateway.budget_manager

    tracker = CostTracker()
    manager = BudgetManager(
        tracker=tracker,
        daily_token_limit=10000,
        daily_cost_limit="10",
    )

    run_batch(
        sample_questions(),
        FakeClient(),
        tracker,
        manager,
        fake_settings(),
    )

    assert gateway.cost_tracker is original_tracker
    assert gateway.budget_manager is original_manager
