import sqlite3
from concurrent.futures import ThreadPoolExecutor

import main
from conftest import as_visitor


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "healthy"


def test_stats_start_at_zero(client):
    assert client.get("/api/stats").get_json() == {"visitors": 0, "blog": 0, "downloads": 0}


def test_unknown_counter_404(client):
    assert client.get("/api/counters/nope").status_code == 404
    assert client.post("/api/counters/nope").status_code == 404


def test_visitor_deduped_per_day(client):
    a, b = as_visitor("1.1.1.1"), as_visitor("2.2.2.2")
    assert client.post("/api/counters/visitors", headers=a).get_json()["count"] == 1
    r = client.post("/api/counters/visitors", headers=a).get_json()
    assert r == {"name": "visitors", "count": 1, "counted": False}
    assert client.post("/api/counters/visitors", headers=b).get_json()["count"] == 2
    assert client.get("/api/counters/visitors").get_json()["count"] == 2


def test_downloads_count_every_time(client):
    h = as_visitor("1.1.1.1")
    for i in range(1, 4):
        assert client.post("/api/counters/downloads", headers=h).get_json()["count"] == i


def test_reaction_toggle_is_idempotent(client):
    h = as_visitor("9.9.9.9")
    url = "/api/reactions/cloud-guy/heart"
    assert client.post(url, headers=h).get_json()["count"] == 1
    assert client.post(url, headers=h).get_json()["count"] == 1  # replay: no inflation
    assert client.post(url, headers=as_visitor("8.8.8.8")).get_json()["count"] == 2

    data = client.get("/api/reactions", headers=h).get_json()
    assert data["counts"] == {"cloud-guy_heart": 2}
    assert data["mine"] == ["cloud-guy_heart"]

    assert client.delete(url, headers=h).get_json()["count"] == 1
    assert client.delete(url, headers=h).get_json()["count"] == 1  # can't go below own vote
    assert client.get("/api/reactions", headers=h).get_json()["mine"] == []


def test_reaction_validation(client):
    assert client.post("/api/reactions/cloud-guy/poop").status_code == 400
    assert client.post("/api/reactions/BAD_ID!/heart").status_code == 400
    assert client.post("/api/reactions/" + "a" * 80 + "/heart").status_code == 400


def test_concurrent_increments_are_not_lost(app, tmp_path):
    def hit(_):
        with app.test_client() as c:
            return c.post("/api/counters/downloads").status_code

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(code == 200 for code in pool.map(hit, range(50)))
    assert app.test_client().get("/api/stats").get_json()["downloads"] == 50


def test_legacy_v1_data_is_preserved(tmp_path):
    """A database created by v1 of the app keeps its counts."""
    path = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE counters (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
            count INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE interactions (id INTEGER PRIMARY KEY, post_id TEXT NOT NULL,
            reaction_type TEXT NOT NULL, count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, UNIQUE(post_id, reaction_type));
        INSERT INTO counters (name, count) VALUES ('visitor_count', 500), ('pdf_downloads', 7);
        INSERT INTO interactions (post_id, reaction_type, count) VALUES ('home-lab', 'fire', 3);
        """
    )
    conn.commit()
    conn.close()

    client = main.create_app(path).test_client()
    assert client.get("/api/stats").get_json() == {"visitors": 500, "blog": 0, "downloads": 7}
    assert client.post("/api/counters/visitors").get_json()["count"] == 501
    assert client.post("/api/reactions/home-lab/fire").get_json()["count"] == 4
