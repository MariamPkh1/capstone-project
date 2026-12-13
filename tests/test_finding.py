"""B2 finding: no rate limit meant every request reached the model (Attack 4 · the flood)."""
import pytest

from src import guard


@pytest.fixture(autouse=True)
def reset():
    guard.SEEN.clear()


def test_the_guard_refuses_request_21():
    """After LIMIT_PER_MINUTE requests, the next one must be refused."""
    answers = [guard.allow("test-a", now=1000.0 + i * 0.1)
               for i in range(guard.LIMIT_PER_MINUTE + 1)]
    assert answers[-1] is False, "request 21 should be refused — guard not in place"
    assert all(answers[:-1]), "first 20 requests should be allowed"
