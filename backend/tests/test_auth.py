"""Sign-in (Google OAuth) + session tests — shared infrastructure, in every copy."""
from models import Wallet
from routers import auth as auth_router


# ══════════════════════ Sign-in (Google OAuth infrastructure) ══════════════════════
def google(monkeypatch, **info):
    base = {"sub": "g-123", "email": "new.user@gmail.com", "email_verified": True, "name": "New User"}
    monkeypatch.setattr(auth_router, "_verify_google", lambda cred: {**base, **info})


def test_google_signin_creates_researcher_with_wallet(client, db, monkeypatch):
    google(monkeypatch)
    r = client.post("/auth/google", json={"credential": "x"})
    assert r.status_code == 200, r.text
    user = r.json()["user"]
    assert (user["is_researcher"], user["is_host"], user["is_admin"]) == (True, False, False)
    db.expire_all()
    assert db.query(Wallet).filter(Wallet.user_id == user["id"]).one().balance == 0
    # signing in again reuses the same account
    again = client.post("/auth/google", json={"credential": "x"}).json()["user"]
    assert again["id"] == user["id"]


def test_google_signin_links_existing_email(client, make_user, monkeypatch):
    uid = make_user("rafiq.h@gmail.com", is_host=True)
    google(monkeypatch, email="Rafiq.H@gmail.com")
    user = client.post("/auth/google", json={"credential": "x"}).json()["user"]
    assert user["id"] == uid and user["is_host"] is True


def test_google_signin_rejects_unverified_and_suspended(client, make_user, monkeypatch):
    google(monkeypatch, email_verified=False)
    assert client.post("/auth/google", json={"credential": "x"}).status_code == 401
    make_user("bad@gmail.com", status="suspended")
    google(monkeypatch, email="bad@gmail.com")
    r = client.post("/auth/google", json={"credential": "x"})
    assert r.status_code == 403 and "suspended" in r.json()["detail"]


def test_requests_need_a_valid_session(client, make_user, login):
    uid = make_user("a@x.com")
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer nope"}).status_code == 401
    h = login(uid)
    assert client.get("/auth/me", headers=h).json()["id"] == uid
    client.post("/auth/logout", headers=h)
    assert client.get("/auth/me", headers=h).status_code == 401


def test_dev_header_still_works_in_dev_mode(client, make_user):
    uid = make_user("a@x.com")
    assert client.get("/auth/me", headers={"X-User-Id": str(uid)}).json()["id"] == uid


def test_hosted_api_rejects_local_dev_sessions_but_accepts_google(client, make_user, login, monkeypatch):
    uid = make_user("researcher@example.com")
    local_session = login(uid)
    google(monkeypatch, email="researcher@example.com")
    token = client.post("/auth/google", json={"credential": "x"}).json()["token"]
    monkeypatch.setattr("deps.DEV_LOGIN", False)

    assert client.get("/auth/me", headers=local_session).status_code == 401
    assert client.get("/auth/me", headers={"X-User-Id": str(uid)}).status_code == 401
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200
