# 🎓 TeachBot

A Python teaching chatbot that tutors students one step at a time. It ships with a web chat UI, a terminal client and a REST API, and is powered by Claude through the Anthropic API.

- **Three teaching styles:** `socratic` (guiding questions), `explain` (direct explanations), `quiz` (one question at a time).
- **Three levels:** `beginner`, `intermediate`, `advanced`.
- **Any subject:** the student types the topic; the tutor adapts.
- **Runs without a key:** with no API key it starts in offline *demo mode*, so you can try the app and run the tests for free.
- **Deploy-ready:** Dockerfile, docker-compose, Render blueprint and GitHub Actions CI included.

```
Browser / CLI ──► FastAPI (api.py) ──► Tutor (tutor.py) ──► Provider (llm.py) ──► Claude API
                                          │
                                   SessionStore (sessions.py)   prompts.py = the teaching "personality"
```

## Quick start (5 minutes)

**Prerequisites:** Python 3.10+ and (optional, for real answers) an Anthropic API key from <https://console.anthropic.com/>.

```bash
git clone https://github.com/<your-username>/teachbot.git
cd teachbot

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

cp .env.example .env               # then edit .env and paste your ANTHROPIC_API_KEY
set -a; source .env; set +a        # load it into your shell (Windows: set the variable manually)

teachbot serve                     # open http://127.0.0.1:8000
```

No key yet? Skip the `.env` step. The app starts in demo mode and tells you so.

Prefer the terminal?

```bash
teachbot chat --subject "Fractions" --level beginner --mode socratic
```

## Deploy it

Full guide with troubleshooting: **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**. The short version:

| Option | Best for | Command / action |
|---|---|---|
| Docker Compose | Your own server or laptop | `cp .env.example .env` → add key → `docker compose up --build -d` |
| Render | Free hosted demo | New → Blueprint → pick this repo → paste `ANTHROPIC_API_KEY` |
| Any Docker host (Fly.io, Railway, Cloud Run) | Production | Build the `Dockerfile`; set `ANTHROPIC_API_KEY`; the app listens on `$PORT` |

## Configuration

All settings are environment variables (see `.env.example`).

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | Your API key. Unset means demo mode. |
| `TEACHBOT_MODEL` | `claude-sonnet-5-5` | Claude model used for tutoring. |
| `TEACHBOT_PROVIDER` | auto | `anthropic` or `mock`. Auto picks `anthropic` when a key exists. |
| `TEACHBOT_MAX_TOKENS` | `1024` | Maximum reply length. |
| `TEACHBOT_MAX_HISTORY` | `30` | Messages remembered per session. |
| `TEACHBOT_SESSION_TTL` | `3600` | Seconds before an idle session expires. |
| `TEACHBOT_MAX_SESSIONS` | `1000` | Cap on concurrent sessions (oldest evicted). |
| `TEACHBOT_MAX_MESSAGE_CHARS` | `4000` | Longer student messages are truncated. |
| `HOST` / `PORT` | `127.0.0.1` / `8000` | Bind address for `teachbot serve`. |

## API

Interactive docs live at `/docs` while the server runs.

```bash
# 1. start a session
curl -s localhost:8000/api/start -H 'content-type: application/json' \
  -d '{"subject":"Photosynthesis","level":"beginner","mode":"socratic"}'
# → {"session_id":"…","subject":"Photosynthesis","level":"beginner","mode":"socratic"}

# 2. chat
curl -s localhost:8000/api/chat -H 'content-type: application/json' \
  -d '{"session_id":"<id>","message":"What is photosynthesis?"}'
# → {"reply":"…"}
```

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness check (used by Docker and hosts) |
| GET | `/api/options` | Available levels and modes |
| POST | `/api/start` | Create a session |
| POST | `/api/chat` | Send a student message, get the tutor's reply |
| DELETE | `/api/session/{id}` | End a session |

## Customize the teaching

- **Change how it teaches:** edit `src/teachbot/prompts.py`. Add a mode by adding an entry to `MODES`, and it appears in the UI automatically.
- **Use another model or provider:** implement `complete(system, messages) -> str` (see `llm.py`) and register it in `make_provider`.
- **Persist sessions across restarts or replicas:** replace `SessionStore` with Redis or a database.

## Development

```bash
make test     # pytest (uses a fake provider; no key or network needed)
make lint     # ruff
make run      # dev server with auto-reload
```

Project layout:

```
src/teachbot/   api.py  cli.py  config.py  llm.py  prompts.py  sessions.py  tutor.py  static/index.html
tests/          unit and API tests
docs/           DEPLOYMENT.md
```

## Security notes

- Keep `ANTHROPIC_API_KEY` in environment variables or your host's secret store. `.env` is git-ignored; never commit it.
- A public deployment lets anyone spend your API credits. Before sharing the URL widely, add authentication or rate limiting (see "Hardening" in the deployment guide) and set a spending limit in the Anthropic Console.
- The UI renders model output as plain text, never HTML.

## License

MIT. See [LICENSE](LICENSE).
