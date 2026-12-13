"""B2 finding (attack 4, the flood): every chat question reached the model, with no limit."""
import io
import json

from evals import run_golden
from src import guard


class _Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_question_21_in_a_minute_is_refused_and_asks_no_model(monkeypatch):
    guard.SEEN.clear()
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    model_calls = []

    def fake_model(req, timeout=60):
        model_calls.append(req)
        body = {"choices": [{"message": {"content": "Your competitive score is 120.0."}}]}
        return _Reply(json.dumps(body).encode())

    monkeypatch.setattr(run_golden.urllib.request, "urlopen", fake_model)
    replies = [run_golden.ask("What is my score with 80 in Georgian, coefficient 1.5?")
               for _ in range(guard.LIMIT_PER_MINUTE + 1)]
    assert len(model_calls) == guard.LIMIT_PER_MINUTE
    assert replies[-1]["status"] == "refused"