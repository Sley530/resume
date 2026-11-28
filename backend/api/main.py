"""
Resume site API — visitor counters and blog reactions.

Flask + SQLite, served by Gunicorn behind Nginx (same origin, under /api).

Design notes
------------
* Counters are incremented atomically with a single UPSERT, so concurrent
  requests across Gunicorn workers never lose an update.
* Visitors are de-duplicated per day using a salted SHA-256 of the client's
  IP + User-Agent. Raw IPs are never stored.
* Reactions are one-per-visitor-per-post-per-type, so the counts can't be
  inflated by clicking repeatedly or replaying requests.
* The schema is backwards compatible with the original version of this app
  (tables ``counters`` and ``interactions``), so existing counts carry over.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone

from flask import Flask, abort, current_app, g, jsonify, request

DB_PATH = os.getenv("DB_PATH", "/data/resume.db")

# Public counter name -> row name in the ``counters`` table.
# Row names are kept from v1 so existing data is preserved.
COUNTERS = {
    "visitors": "visitor_count",
    "blog": "blog_views",
    "downloads": "pdf_downloads",
}
# Counters that should only count once per visitor per day.
DEDUPED_COUNTERS = {"visitors", "blog"}

REACTION_TYPES = {"heart", "thumbsup", "fire", "laugh", "clap"}
POST_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS counters (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS interactions (
    id INTEGER PRIMARY KEY,
    post_id TEXT NOT NULL,
    reaction_type TEXT NOT NULL,
    count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(post_id, reaction_type)
);
CREATE TABLE IF NOT EXISTS visits (
    counter TEXT NOT NULL,
    visitor TEXT NOT NULL,
    day TEXT NOT NULL,
    PRIMARY KEY (counter, visitor, day)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS reaction_votes (
    post_id TEXT NOT NULL,
    reaction_type TEXT NOT NULL,
    visitor TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (post_id, reaction_type, visitor)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

log = logging.getLogger("resume-api")


# --------------------------------------------------------------------------
# Database helpers
# --------------------------------------------------------------------------
def connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=5, isolation_level=None)  # autocommit
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: str) -> str:
    """Create tables (idempotent) and return the hashing salt."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with closing(connect(path)) as conn:
        # Switching to WAL needs an exclusive lock; retry briefly in case
        # another process is starting up at the same moment.
        for attempt in range(20):
            try:
                conn.execute("PRAGMA journal_mode = WAL")
                break
            except sqlite3.OperationalError:
                if attempt == 19:
                    raise
                time.sleep(0.25)
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('salt', ?)",
            (secrets.token_hex(32),),
        )
        # Prune visit records older than 2 days; only "today" matters.
        conn.execute("DELETE FROM visits WHERE day < date('now', '-2 day')")
        return conn.execute("SELECT value FROM settings WHERE key = 'salt'").fetchone()[0]


def db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect(current_app.config["DB_PATH"])
    return g.db


def read_counter(name: str) -> int:
    row = db().execute(
        "SELECT count FROM counters WHERE name = ?", (COUNTERS[name],)
    ).fetchone()
    return row["count"] if row else 0


def bump_counter(name: str) -> int:
    row = db().execute(
        """
        INSERT INTO counters (name, count) VALUES (?, 1)
        ON CONFLICT(name) DO UPDATE
            SET count = count + 1, updated_at = CURRENT_TIMESTAMP
        RETURNING count
        """,
        (COUNTERS[name],),
    ).fetchone()
    return row["count"]


def reaction_count(post_id: str, rtype: str) -> int:
    row = db().execute(
        "SELECT count FROM interactions WHERE post_id = ? AND reaction_type = ?",
        (post_id, rtype),
    ).fetchone()
    return row["count"] if row else 0


# --------------------------------------------------------------------------
# Visitor identity (privacy-preserving)
# --------------------------------------------------------------------------
def client_ip() -> str:
    # Nginx sets X-Real-IP (from CF-Connecting-IP when behind Cloudflare).
    # The backend is only reachable from Nginx, so this header is trusted.
    return request.headers.get("X-Real-IP") or request.remote_addr or "unknown"


def visitor_id() -> str:
    ua = request.headers.get("User-Agent", "")[:256]
    raw = f"{current_app.config['SALT']}|{client_ip()}|{ua}".encode()
    return hashlib.sha256(raw).hexdigest()


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


# --------------------------------------------------------------------------
# App factory
# --------------------------------------------------------------------------
def create_app(db_path: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path or DB_PATH
    app.config["SALT"] = init_db(app.config["DB_PATH"])
    app.json.sort_keys = False

    @app.teardown_appcontext
    def close_db(_exc):
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    @app.after_request
    def no_cache(resp):
        resp.headers.setdefault("Cache-Control", "no-store")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(405)
    def http_error(err):
        return jsonify(error=err.description), err.code

    @app.errorhandler(Exception)
    def unhandled(err):
        if hasattr(err, "code") and hasattr(err, "description"):
            return jsonify(error=err.description), err.code
        log.exception("Unhandled error")
        return jsonify(error="Internal server error"), 500

    # ---- Health -----------------------------------------------------------
    @app.get("/api/health")
    def health():
        db().execute("SELECT 1")
        return jsonify(status="healthy", time=datetime.now(timezone.utc).isoformat())

    # ---- Counters ---------------------------------------------------------
    @app.get("/api/stats")
    def stats():
        return jsonify({name: read_counter(name) for name in COUNTERS})

    @app.get("/api/counters/<name>")
    def get_counter(name):
        if name not in COUNTERS:
            abort(404, "Unknown counter")
        return jsonify(name=name, count=read_counter(name))

    @app.post("/api/counters/<name>")
    def hit_counter(name):
        if name not in COUNTERS:
            abort(404, "Unknown counter")
        counted = True
        if name in DEDUPED_COUNTERS:
            cur = db().execute(
                "INSERT OR IGNORE INTO visits (counter, visitor, day) VALUES (?, ?, ?)",
                (name, visitor_id(), today()),
            )
            counted = cur.rowcount == 1
        count = bump_counter(name) if counted else read_counter(name)
        return jsonify(name=name, count=count, counted=counted)

    # ---- Reactions --------------------------------------------------------
    def validate(post_id: str, rtype: str):
        if not POST_ID_RE.match(post_id):
            abort(400, "Invalid post id")
        if rtype not in REACTION_TYPES:
            abort(400, "Invalid reaction type")

    @app.get("/api/reactions")
    def list_reactions():
        me = visitor_id()
        rows = db().execute(
            "SELECT post_id, reaction_type, count FROM interactions WHERE count > 0"
        ).fetchall()
        mine = db().execute(
            "SELECT post_id, reaction_type FROM reaction_votes WHERE visitor = ?", (me,)
        ).fetchall()
        return jsonify(
            counts={f"{r['post_id']}_{r['reaction_type']}": r["count"] for r in rows},
            mine=sorted(f"{r['post_id']}_{r['reaction_type']}" for r in mine),
        )

    @app.route("/api/reactions/<post_id>/<rtype>", methods=["POST", "DELETE"])
    def react(post_id, rtype):
        validate(post_id, rtype)
        conn = db()
        me = visitor_id()
        conn.execute("BEGIN IMMEDIATE")
        try:
            if request.method == "POST":
                cur = conn.execute(
                    "INSERT OR IGNORE INTO reaction_votes (post_id, reaction_type, visitor) "
                    "VALUES (?, ?, ?)",
                    (post_id, rtype, me),
                )
                if cur.rowcount == 1:
                    conn.execute(
                        """
                        INSERT INTO interactions (post_id, reaction_type, count) VALUES (?, ?, 1)
                        ON CONFLICT(post_id, reaction_type) DO UPDATE
                            SET count = count + 1, updated_at = CURRENT_TIMESTAMP
                        """,
                        (post_id, rtype),
                    )
            else:
                cur = conn.execute(
                    "DELETE FROM reaction_votes "
                    "WHERE post_id = ? AND reaction_type = ? AND visitor = ?",
                    (post_id, rtype, me),
                )
                if cur.rowcount == 1:
                    conn.execute(
                        "UPDATE interactions SET count = MAX(count - 1, 0), "
                        "updated_at = CURRENT_TIMESTAMP "
                        "WHERE post_id = ? AND reaction_type = ?",
                        (post_id, rtype),
                    )
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        return jsonify(
            postId=post_id,
            type=rtype,
            count=reaction_count(post_id, rtype),
            active=request.method == "POST",
        )

    return app


if os.getenv("RESUME_API_NO_AUTOINIT") != "1":
    # Gunicorn imports ``main:app``; build it at import time.
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")),
            debug=os.getenv("FLASK_DEBUG") == "1")
