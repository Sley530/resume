# Cloud Resume Challenge — self-hosted on a Synology NAS

Live: **https://wesleyjeantyresume.com**

My [Cloud Resume Challenge](https://cloudresumechallenge.dev/) project. It started on Google Cloud
(Cloud Functions + Firestore + Terraform) and now runs as a small Docker Compose stack on my Synology
DS925+, published to the internet through a Cloudflare Tunnel (no open router ports).

```
Visitor ──HTTPS──▶ Cloudflare (DNS · TLS · CDN · WAF)
                        │  Cloudflare Tunnel (outbound-only)
                        ▼
              ┌──────── Synology NAS · Docker ────────┐
              │ cloudflared ─▶ nginx ──/api──▶ Flask  │
              │               (static)        (gunicorn)
              │                                  │    │
              │                         SQLite (volume)│
              └───────────────────────────────────────┘
```

## What's in here

| Path | What |
| --- | --- |
| `frontend/` | Static site: home, resume, Field Notes (`/notes`), 404. Vanilla HTML/CSS/JS, no CDNs, self-hosted fonts. |
| `frontend/Paul-Wesley_Jeanty_Resume.pdf` | Generated from `/resume` by `scripts/build-pdf.sh`. |
| `backend/api/main.py` | Flask API: visitor/blog/download counters and blog reactions. |
| `backend/tests/` | pytest suite (runs in CI). |
| `nginx.conf` | Static hosting, `/api` reverse proxy, rate limiting, security headers (CSP etc.). |
| `docker-compose.yml` | `volume-init` → `backend` → `frontend` → `cloudflared`, health-checked startup. |
| `.github/workflows/ci.yml` | Tests, image build, `nginx -t`, compose validation. |
| `NAS/` | Synology + Cloudflare setup guides. |

## Features

- **Modern, responsive UI** — dark/light theme (follows OS, remembers choice), accessible markup,
  reduced-motion support, Open Graph + JSON-LD for SEO.
- **Real PDF resume** — generated from the print stylesheet, so text is selectable and ATS-friendly.
- **Live "How this site runs" panel** — API status, round-trip latency and counters from the API.
- **API that can't be trivially inflated** — unique visitors are counted once per day using a salted
  hash of IP + User-Agent (raw IPs are never stored); reactions are one per visitor; counters are
  atomic SQL UPSERTs; inputs are allow-listed; Nginx rate-limits `/api`.
- **Hardened containers** — non-root API user, read-only root FS, `no-new-privileges`,
  tunnel token passed via env (not on the command line).

## API

All endpoints are same-origin under `/api` (proxied by Nginx).

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | Health check (also exposed at `/health`) |
| GET | `/api/stats` | `{"visitors", "blog", "downloads"}` |
| GET | `/api/counters/{visitors\|blog\|downloads}` | Read one counter |
| POST | `/api/counters/{visitors\|blog\|downloads}` | Count a hit (visitors/blog de-duplicated per day) |
| GET | `/api/reactions` | `{"counts": {"post_type": n}, "mine": [...]}` |
| POST / DELETE | `/api/reactions/{postId}/{type}` | Add / remove your reaction (`heart`, `thumbsup`, `fire`, `laugh`, `clap`) |

## Local development (no Docker needed)

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
.venv/bin/pytest -q backend/tests          # run tests
.venv/bin/python scripts/dev_server.py     # http://localhost:8000
scripts/build-pdf.sh                       # regenerate the resume PDF (dev server running)
```

## Deploy / update on the NAS

```bash
# from this repo, copy to the NAS (or git pull on the NAS)
rsync -av --exclude .git --exclude .venv --exclude .dev-data ./ admin@<nas-ip>:/volume2/docker/resume/

# on the NAS
cd /volume2/docker/resume
sudo docker compose up -d --build
sudo docker compose ps        # all services should be "healthy"
```

`.env` must contain `CLOUDFLARE_TUNNEL_TOKEN` (see `.env.example`).

### Upgrading from v1

v2 reuses the existing `resume_data` volume and database tables, so visitor/download/reaction counts
carry over. The one-shot `volume-init` service fixes volume ownership for the new non-root API user.
Old routes (`/visitor`, `/blog`, `/downloads`, `/interactions`) are replaced by `/api/...`;
`/health` still works. Note: `nginx.conf` is a single-file bind mount, so after changing it run
`docker compose up -d --force-recreate frontend` (a plain reload keeps the old file). After deploying, purge the Cloudflare cache once so browsers pick up the new
CSS/JS.

## Updating resume content

Edit `frontend/resume.html` (and the matching timeline/skills on `frontend/index.html`), then run
`scripts/build-pdf.sh` so the downloadable PDF matches. Bump the `?v=` on the PDF link in
`resume.html` so Cloudflare serves the new file immediately.
