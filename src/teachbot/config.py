"""Runtime configuration, read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    provider: str          # "anthropic" or "mock"
    api_key: str | None
    model: str
    max_tokens: int
    max_history: int       # messages kept per session
    session_ttl: int       # seconds of inactivity before a session expires
    max_sessions: int
    max_message_chars: int

    @classmethod
    def from_env(cls) -> Settings:
        api_key = os.environ.get("ANTHROPIC_API_KEY") or None
        provider = os.environ.get("TEACHBOT_PROVIDER", "").lower()
        if not provider:
            # No key? Fall back to the offline demo provider instead of crashing.
            provider = "anthropic" if api_key else "mock"
        return cls(
            provider=provider,
            api_key=api_key,
            model=os.environ.get("TEACHBOT_MODEL", "claude-sonnet-5-5"),
            max_tokens=_int("TEACHBOT_MAX_TOKENS", 1024),
            max_history=_int("TEACHBOT_MAX_HISTORY", 30),
            session_ttl=_int("TEACHBOT_SESSION_TTL", 3600),
            max_sessions=_int("TEACHBOT_MAX_SESSIONS", 1000),
            max_message_chars=_int("TEACHBOT_MAX_MESSAGE_CHARS", 4000),
        )
