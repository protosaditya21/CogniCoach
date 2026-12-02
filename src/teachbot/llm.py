"""LLM providers. `AnthropicProvider` calls Claude; `MockProvider` works offline."""

from __future__ import annotations

from typing import Protocol

from .config import Settings


class LLMError(RuntimeError):
    """Raised when the model backend fails."""


class Provider(Protocol):
    def complete(self, system: str, messages: list[dict]) -> str: ...


class AnthropicProvider:
    def __init__(self, settings: Settings) -> None:
        if not settings.api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set.")
        import anthropic

        self._anthropic = anthropic
        self._client = anthropic.Anthropic(api_key=settings.api_key)
        self._model = settings.model
        self._max_tokens = settings.max_tokens

    def complete(self, system: str, messages: list[dict]) -> str:
        try:
            resp = self._client.messages.create(
                model=self._model,
                max_tokens=self._max_tokens,
                system=system,
                messages=messages,
            )
        except self._anthropic.APIError as exc:
            raise LLMError(f"Model request failed: {exc}") from exc
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")


class MockProvider:
    """Deterministic offline provider for demos, tests and CI. Not a real tutor."""

    def complete(self, system: str, messages: list[dict]) -> str:
        last = messages[-1]["content"] if messages else ""
        return (
            "[demo mode: no ANTHROPIC_API_KEY set] You said: "
            f"\"{last[:200]}\". What do you already know about this, and where do you get stuck?"
        )


def make_provider(settings: Settings) -> Provider:
    if settings.provider == "anthropic":
        return AnthropicProvider(settings)
    if settings.provider == "mock":
        return MockProvider()
    raise LLMError(f"Unknown TEACHBOT_PROVIDER: {settings.provider!r}")
