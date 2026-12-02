import pytest
from fastapi.testclient import TestClient

from teachbot.api import create_app
from teachbot.config import Settings
from teachbot.llm import LLMError
from teachbot.tutor import Tutor


def make_settings(**kw):
    base = {
        "provider": "mock", "api_key": None, "model": "m", "max_tokens": 100,
        "max_history": 6, "session_ttl": 3600, "max_sessions": 10, "max_message_chars": 50,
    }
    base.update(kw)
    return Settings(**base)


class FakeProvider:
    def __init__(self):
        self.calls = []

    def complete(self, system, messages):
        self.calls.append((system, list(messages)))
        return f"answer {len(messages)}"


class FailingProvider:
    def complete(self, system, messages):
        raise LLMError("boom")


@pytest.fixture
def fake():
    return FakeProvider()


@pytest.fixture
def client(fake):
    return TestClient(create_app(Tutor(make_settings(), fake)))


def start(client, **kw):
    r = client.post("/api/start", json=kw)
    assert r.status_code == 200
    return r.json()["session_id"]


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_index_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "TeachBot" in r.text


def test_options(client):
    data = client.get("/api/options").json()
    assert "socratic" in data["modes"] and "beginner" in data["levels"]


def test_chat_flow_keeps_history(client, fake):
    sid = start(client, subject="Algebra", level="advanced", mode="quiz")
    assert client.post("/api/chat", json={"session_id": sid, "message": "hi"}).json() == {"reply": "answer 1"}
    assert client.post("/api/chat", json={"session_id": sid, "message": "again"}).json() == {"reply": "answer 3"}
    system, msgs = fake.calls[-1]
    assert "Algebra" in system and "advanced" in system and "Quiz" in system
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]


def test_invalid_level_and_mode_fall_back(client, fake):
    sid = start(client, subject="x", level="nope", mode="nope")
    client.post("/api/chat", json={"session_id": sid, "message": "hi"})
    system, _ = fake.calls[-1]
    assert "beginner" in system and "Socratically" in system


def test_unknown_session_404(client):
    r = client.post("/api/chat", json={"session_id": "nope", "message": "hi"})
    assert r.status_code == 404


def test_blank_message_400(client):
    sid = start(client)
    r = client.post("/api/chat", json={"session_id": sid, "message": "   "})
    assert r.status_code == 400


def test_long_message_truncated(client, fake):
    sid = start(client)
    client.post("/api/chat", json={"session_id": sid, "message": "x" * 500})
    assert len(fake.calls[-1][1][-1]["content"]) == 50


def test_llm_failure_returns_502_and_rolls_back():
    tutor = Tutor(make_settings(), FailingProvider())
    c = TestClient(create_app(tutor))
    sid = start(c)
    assert c.post("/api/chat", json={"session_id": sid, "message": "hi"}).status_code == 502
    assert tutor.sessions.get(sid).messages == []


def test_history_is_capped_and_starts_with_user(client, fake):
    sid = start(client)
    for i in range(10):
        client.post("/api/chat", json={"session_id": sid, "message": f"m{i}"})
    msgs = fake.calls[-1][1]
    assert len(msgs) <= 6 and msgs[0]["role"] == "user"


def test_delete_session(client):
    sid = start(client)
    assert client.delete(f"/api/session/{sid}").json() == {"deleted": True}
    assert client.post("/api/chat", json={"session_id": sid, "message": "hi"}).status_code == 404
