"""The Tutor ties together sessions, prompts and the LLM provider."""

from __future__ import annotations

from .config import Settings
from .llm import LLMError, Provider, make_provider
from .prompts import LEVELS, MODES, build_system_prompt
from .sessions import Session, SessionStore


class Tutor:
    def __init__(self, settings: Settings | None = None, provider: Provider | None = None) -> None:
        self.settings = settings or Settings.from_env()
        self.provider = provider or make_provider(self.settings)
        self.sessions = SessionStore(
            ttl=self.settings.session_ttl,
            max_sessions=self.settings.max_sessions,
            max_history=self.settings.max_history,
        )

    def start(self, subject: str, level: str = "beginner", mode: str = "socratic") -> Session:
        subject = subject.strip()[:200] or "general learning"
        if level not in LEVELS:
            level = "beginner"
        if mode not in MODES:
            mode = "socratic"
        return self.sessions.create(subject, level, mode)

    def reply(self, session: Session, user_text: str) -> str:
        text = user_text.strip()[: self.settings.max_message_chars]
        if not text:
            raise ValueError("Message is empty.")
        self.sessions.append(session, "user", text)
        system = build_system_prompt(session.subject, session.level, session.mode)
        try:
            answer = self.provider.complete(system, list(session.messages))
        except LLMError:
            # Roll back so the failed turn doesn't poison the history.
            session.messages.pop()
            raise
        self.sessions.append(session, "assistant", answer)
        return answer
