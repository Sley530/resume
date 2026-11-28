import os
import sys

os.environ["RESUME_API_NO_AUTOINIT"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

import pytest  # noqa: E402

import main  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    return main.create_app(str(tmp_path / "test.db"))


@pytest.fixture()
def client(app):
    return app.test_client()


def as_visitor(ip, ua="pytest"):
    return {"X-Real-IP": ip, "User-Agent": ua}
