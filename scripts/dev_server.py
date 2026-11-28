"""
Local preview without Docker: serves ./frontend like Nginx does (clean URLs,
404 page) and mounts the real Flask API under /api.

    python3 -m venv .venv && .venv/bin/pip install -r backend/requirements-dev.txt
    .venv/bin/python scripts/dev_server.py        # http://localhost:8000
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["RESUME_API_NO_AUTOINIT"] = "1"
sys.path.insert(0, str(ROOT / "backend" / "api"))

from flask import abort, send_from_directory  # noqa: E402

import main  # noqa: E402

FRONTEND = ROOT / "frontend"
app = main.create_app(os.getenv("DB_PATH", str(ROOT / ".dev-data" / "resume.db")))


@app.get("/", defaults={"path": "index.html"})
@app.get("/<path:path>")
def static_site(path):
    for candidate in (path, f"{path}.html", f"{path}/index.html"):
        f = FRONTEND / candidate
        if f.is_file() and FRONTEND in f.resolve().parents:
            return send_from_directory(FRONTEND, candidate)
    abort(404)


@app.errorhandler(404)
def not_found(err):
    from flask import request
    if request.path.startswith("/api/"):
        return {"error": err.description}, 404
    return send_from_directory(FRONTEND, "404.html"), 404


if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", "8000")), debug=True)
