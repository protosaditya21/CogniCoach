"""FastAPI app: REST endpoints plus the single-page web UI."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .llm import LLMError
from .prompts import LEVELS, MODES
from .tutor import Tutor

log = logging.getLogger("teachbot")
STATIC = Path(__file__).parent / "static"


class StartRequest(BaseModel):
    subject: str = Field(default="general learning", max_length=200)
    level: str = "beginner"
    mode: str = "socratic"


class StartResponse(BaseModel):
    session_id: str
    subject: str
    level: str
    mode: str


class ChatRequest(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=8000)


class ChatResponse(BaseModel):
    reply: str


def create_app(tutor: Tutor | None = None) -> FastAPI:
    app = FastAPI(title="TeachBot", version=__version__)
    app.state.tutor = tutor or Tutor()

    def _tutor() -> Tutor:
        return app.state.tutor

    @app.get("/health")
    def health() -> dict:
        t = _tutor()
        return {"status": "ok", "version": __version__, "provider": t.settings.provider}

    @app.get("/api/options")
    def options() -> dict:
        return {"levels": list(LEVELS), "modes": list(MODES)}

    @app.post("/api/start", response_model=StartResponse)
    def start(req: StartRequest) -> StartResponse:
        s = _tutor().start(req.subject, req.level, req.mode)
        return StartResponse(session_id=s.id, subject=s.subject, level=s.level, mode=s.mode)

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(req: ChatRequest) -> ChatResponse:
        t = _tutor()
        sess = t.sessions.get(req.session_id)
        if sess is None:
            raise HTTPException(404, "Session not found or expired. Start a new one.")
        try:
            return ChatResponse(reply=t.reply(sess, req.message))
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        except LLMError as exc:
            log.error("LLM failure: %s", exc)
            raise HTTPException(502, "The tutor is unavailable right now. Please try again.") from exc

    @app.delete("/api/session/{session_id}")
    def end(session_id: str) -> dict:
        return {"deleted": _tutor().sessions.delete(session_id)}

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


def app_factory() -> FastAPI:
    """Entry point for `uvicorn teachbot.api:app_factory --factory`."""
    logging.basicConfig(level=logging.INFO)
    return create_app()
