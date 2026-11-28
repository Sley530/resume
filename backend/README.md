# Resume API

Flask + SQLite, run by Gunicorn in a non-root container. See the root README for the endpoint table.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q tests
```

## Data model (SQLite, WAL mode)

| Table | Purpose |
| --- | --- |
| `counters` | `visitor_count`, `blog_views`, `pdf_downloads` (names kept from v1) |
| `interactions` | Aggregate reaction counts per `(post_id, reaction_type)` |
| `visits` | `(counter, visitor_hash, day)` for once-per-day de-duplication; pruned on start |
| `reaction_votes` | `(post_id, reaction_type, visitor_hash)` so each visitor reacts once |
| `settings` | Random salt for visitor hashes (generated on first start) |

`visitor_hash = sha256(salt | client IP | User-Agent)`. The client IP comes from `X-Real-IP`, which
Nginx sets from Cloudflare's `CF-Connecting-IP`. The API is only reachable from Nginx, so the header
is trusted.

## Configuration

| Env var | Default | |
| --- | --- | --- |
| `DB_PATH` | `/data/resume.db` | SQLite file (mount a volume at `/data`) |
| `LOG_LEVEL` | `INFO` | |
| `PORT` | `5000` | Only used by `python main.py` |

## Inspecting data on the NAS

```bash
sudo docker exec -it resume-api python -c \
  "import sqlite3; c=sqlite3.connect('/data/resume.db'); print(c.execute('select name,count from counters').fetchall())"
```
