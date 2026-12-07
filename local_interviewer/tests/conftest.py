"""Repository tests must never spend a configured provider's quota."""
import pytest


@pytest.fixture(autouse=True)
def no_live_ai(monkeypatch):
    monkeypatch.setenv('INTERVIEW_AI_ENABLED','0')
