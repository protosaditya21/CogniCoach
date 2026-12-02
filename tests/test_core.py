import time

import pytest

from teachbot.config import Settings
from teachbot.llm import AnthropicProvider, LLMError, MockProvider, make_provider
from teachbot.prompts import build_system_prompt
from teachbot.sessions import SessionStore


def test_settings_fall_back_to_mock_without_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("TEACHBOT_PROVIDER", raising=False)
    assert Settings.from_env().provider == "mock"


def test_settings_use_anthropic_with_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.delenv("TEACHBOT_PROVIDER", raising=False)
    s = Settings.from_env()
    assert s.provider == "anthropic" and s.model == "claude-sonnet-5-5"


def test_bad_int_env_uses_default(monkeypatch):
    monkeypatch.setenv("TEACHBOT_MAX_TOKENS", "abc")
    assert Settings.from_env().max_tokens == 1024


def test_anthropic_provider_requires_key():
    s = Settings("anthropic", None, "m", 10, 10, 10, 10, 10)
    with pytest.raises(LLMError):
        AnthropicProvider(s)


def test_unknown_provider():
    with pytest.raises(LLMError):
        make_provider(Settings("zzz", None, "m", 10, 10, 10, 10, 10))


def test_mock_provider_replies():
    assert "hello" in MockProvider().complete("s", [{"role": "user", "content": "hello"}])


def test_prompt_contains_parameters():
    p = build_system_prompt("Chemistry", "intermediate", "explain")
    assert "Chemistry" in p and "intermediate" in p and "direct explanations" in p


def test_sessions_expire():
    st = SessionStore(ttl=0)
    s = st.create("a", "beginner", "socratic")
    time.sleep(0.01)
    assert st.get(s.id) is None


def test_sessions_capped():
    st = SessionStore(max_sessions=3)
    for _ in range(10):
        st.create("a", "beginner", "socratic")
    assert len(st._data) <= 3
