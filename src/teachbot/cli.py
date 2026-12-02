"""Command line interface: `teachbot chat` or `teachbot serve`."""

from __future__ import annotations

import argparse
import os
import sys

from .llm import LLMError
from .prompts import LEVELS, MODES


def _chat(args: argparse.Namespace) -> int:
    from .tutor import Tutor

    tutor = Tutor()
    if tutor.settings.provider == "mock":
        print("(Demo mode: set ANTHROPIC_API_KEY for the real tutor.)")
    sess = tutor.start(args.subject, args.level, args.mode)
    print(f"TeachBot: {sess.subject} | {sess.level} | {sess.mode}. Type 'quit' to exit.\n")
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if text.lower() in {"quit", "exit"}:
            return 0
        if not text:
            continue
        try:
            print(f"\nbot> {tutor.reply(sess, text)}\n")
        except LLMError as exc:
            print(f"[error] {exc}", file=sys.stderr)


def _serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run(
        "teachbot.api:app_factory",
        factory=True,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="teachbot", description="Socratic teaching chatbot")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("chat", help="chat in the terminal")
    c.add_argument("--subject", default="general learning")
    c.add_argument("--level", choices=list(LEVELS), default="beginner")
    c.add_argument("--mode", choices=list(MODES), default="socratic")
    c.set_defaults(func=_chat)

    s = sub.add_parser("serve", help="run the web server")
    s.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    s.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    s.add_argument("--reload", action="store_true", help="auto-reload (development)")
    s.set_defaults(func=_serve)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
