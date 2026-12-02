# Deployment Guide

This guide takes you from a fresh clone to a running, public TeachBot. Pick **one** option.

- [0. Before you start](#0-before-you-start)
- [1. Run locally](#1-run-locally)
- [2. Docker Compose (your own server)](#2-docker-compose-your-own-server)
- [3. Render (free hosted)](#3-render-free-hosted)
- [4. Other container hosts](#4-other-container-hosts-flyio-railway-cloud-run)
- [5. HTTPS reverse proxy (VPS)](#5-https-reverse-proxy-vps)
- [6. Hardening for public use](#6-hardening-for-public-use)
- [7. Troubleshooting](#7-troubleshooting)

## 0. Before you start

1. **Get an API key.** Sign in at <https://console.anthropic.com/>, create a key and set a monthly spend limit.
2. **Put the code on GitHub** (needed for Render and CI):
   ```bash
   git init && git add . && git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/<you>/teachbot.git
   git push -u origin main
   ```
3. **Check that the app works first**, with no key, in demo mode:
   ```bash
   pip install -e ".[dev]" && pytest -q
   ```
   All tests should pass.

## 1. Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
export ANTHROPIC_API_KEY="sk-ant-..."
teachbot serve --host 0.0.0.0 --port 8000
```

Open <http://localhost:8000>. Check <http://localhost:8000/health>. It should report `"provider":"anthropic"`. If it says `"mock"`, the key was not picked up.

## 2. Docker Compose (your own server)

Requires Docker 20.10+ with the Compose plugin.

```bash
cp .env.example .env
nano .env                      # set ANTHROPIC_API_KEY=sk-ant-...
docker compose up --build -d   # build and start in the background
curl localhost:8000/health     # expect {"status":"ok",...,"provider":"anthropic"}
```

Everyday commands:

```bash
docker compose logs -f         # watch logs
docker compose restart         # restart
docker compose down            # stop
git pull && docker compose up --build -d   # update to the latest code
```

The container restarts automatically after a reboot (`restart: unless-stopped`).

## 3. Render (free hosted)

1. Push the repo to GitHub (step 0).
2. In Render, choose **New → Blueprint** and select your repo. Render reads `render.yaml`.
3. When prompted, paste `ANTHROPIC_API_KEY`.
4. Click **Apply**. The first build takes a few minutes.
5. Open the `https://teachbot-xxxx.onrender.com` URL Render shows.

Notes:

- Free instances sleep when idle, so the first request after a pause is slow.
- Sessions live in memory and are lost when the instance restarts. Students simply start a new session.
- Render supplies `$PORT`, and the Dockerfile already uses it.

## 4. Other container hosts (Fly.io, Railway, Cloud Run)

Any host that runs a Docker image works. The contract is simple:

| Requirement | How TeachBot meets it |
|---|---|
| Listens on `$PORT` | The Dockerfile `CMD` binds `0.0.0.0:$PORT` (default 8000). |
| Health endpoint | `GET /health` returns 200. |
| Secrets as env vars | Set `ANTHROPIC_API_KEY` in the host's secret manager, not in the image. |

Examples:

```bash
# Fly.io
fly launch --no-deploy            # accept the Dockerfile; internal port 8000
fly secrets set ANTHROPIC_API_KEY=sk-ant-...
fly deploy

# Google Cloud Run
gcloud run deploy teachbot --source . --region us-central1 \
  --allow-unauthenticated --set-env-vars TEACHBOT_MODEL=claude-sonnet-5-5 \
  --set-secrets ANTHROPIC_API_KEY=anthropic-key:latest
```

Railway: **New Project → Deploy from GitHub repo**, then add `ANTHROPIC_API_KEY` under Variables.

**Scaling beyond one instance:** sessions are stored in process memory, so run a single instance (or enable sticky sessions). To run several replicas, replace `SessionStore` in `sessions.py` with a Redis-backed store that has the same methods.

## 5. HTTPS reverse proxy (VPS)

If you run Docker Compose on a VPS, put Caddy in front for automatic HTTPS. Point your domain's DNS A record at the server, then install Caddy and use this `Caddyfile`:

```
tutor.example.com {
    reverse_proxy localhost:8000
}
```

```bash
sudo systemctl reload caddy
```

Then bind TeachBot to localhost only by changing the compose port to `"127.0.0.1:8000:8000"`.

## 6. Hardening for public use

A public URL means anyone can spend your API credits. Before sharing widely:

1. **Set a spend limit** in the Anthropic Console.
2. **Add authentication**: simplest is HTTP basic auth or an access policy in your reverse proxy or host (Cloudflare Access, Render/Fly private networking).
3. **Rate limit** at the proxy (for example Caddy or nginx `limit_req`) or add a middleware such as `slowapi`.
4. **Lower the caps** if needed: `TEACHBOT_MAX_TOKENS=512`, `TEACHBOT_MAX_MESSAGE_CHARS=1500`, `TEACHBOT_MAX_SESSIONS=200`.
5. **Rotate the key** if it is ever exposed: revoke it in the Console, create a new one and update your host's secret.

## 7. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `/health` shows `"provider":"mock"` | `ANTHROPIC_API_KEY` is not set in the running environment. Check `.env` (Compose) or the host's variables, then restart. |
| Chat shows "The tutor is unavailable" (HTTP 502) | The Anthropic call failed. Check `docker compose logs` for the reason: invalid key, no credits, rate limit or a wrong `TEACHBOT_MODEL`. |
| "Session not found or expired" | The server restarted or the session idled past `TEACHBOT_SESSION_TTL`. Press Start again. |
| Port 8000 already in use | Change the left side of the compose mapping, for example `"8080:8000"`, or stop the other process. |
| Render service returns 502 or times out on first load | Free instances are waking up. Wait about 30 seconds and refresh. |
| `command not found: teachbot` | The virtualenv is not active, or run `pip install -e .` again. |
| Windows: `source` not recognised | Use `.venv\Scripts\activate` and `set ANTHROPIC_API_KEY=...` (cmd) or `$env:ANTHROPIC_API_KEY="..."` (PowerShell). |
