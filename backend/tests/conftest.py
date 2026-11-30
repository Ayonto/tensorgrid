"""Tests run against a throwaway SQLite file — never the shared TiDB database."""
import os
import sys
import tempfile

_db = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.update(DATABASE_URL=f"sqlite:///{_db}", DB_SSL="false", DEV_LOGIN="true",
                  GOOGLE_CLIENT_ID="test-client.apps.googleusercontent.com")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402  (creates the tables)
from database import Base, SessionLocal, engine  # noqa: E402
from models import User, Wallet  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


@pytest.fixture
def make_user(db):
    def _make(email, **caps):
        u = User(email=email, full_name=email.split("@")[0].title(), status=caps.pop("status", "active"), **caps)
        db.add(u)
        db.flush()
        db.add(Wallet(user_id=u.id, balance=0, reserved=0, currency="BDT"))
        db.commit()
        return u.id
    return _make


@pytest.fixture
def login(client):
    """Sign in via developer login; returns auth headers."""
    def _login(user_id):
        r = client.post("/auth/dev-login", json={"user_id": user_id})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['token']}"}
    return _login
