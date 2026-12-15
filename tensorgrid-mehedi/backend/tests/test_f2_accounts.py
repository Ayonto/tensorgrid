"""F2 · RBAC & multi-capability accounts (Member-3) — accounts, sessions, admin control."""
import pytest

from routers import auth as auth_router


# ══════════════════════ F2 · RBAC & accounts ══════════════════════
def test_sessions_list_and_revoke(client, make_user, login):
    uid, other = make_user("a@x.com"), make_user("b@x.com")
    h1, h2 = login(uid), login(uid)
    rows = client.get("/accounts/sessions", headers=h1).json()
    assert len(rows) == 2 and sum(r["is_current"] for r in rows) == 1
    # someone else's session id is invisible
    other_sess = client.get("/accounts/sessions", headers=login(other)).json()[0]["id"]
    assert client.delete(f"/accounts/sessions/{other_sess}", headers=h1).status_code == 404
    assert client.post("/accounts/sessions/revoke-others", headers=h1).json()["revoked"] == 1
    assert client.get("/auth/me", headers=h2).status_code == 401
    assert client.get("/auth/me", headers=h1).status_code == 200


def test_profile_update_validates(client, make_user, login):
    h = login(make_user("a@x.com"))
    assert client.put("/accounts/me", json={"phone": "12345"}, headers=h).status_code == 422
    r = client.put("/accounts/me", json={"phone": "01712345678", "home_address": "Dhanmondi, Dhaka"}, headers=h)
    assert r.status_code == 200 and r.json()["phone"] == "01712345678"


def test_researcher_cannot_use_admin_features(client, make_user, login):
    h = login(make_user("a@x.com"))
    r = client.get("/admin/users", headers=h)
    assert r.status_code == 403 and "Admin capability required" in r.json()["detail"]
    assert client.put("/admin/users/1/capabilities", json={"is_admin": True}, headers=h).status_code == 403


HOST_REQ = {"legal_name": "Ayesha Karim", "national_id": "1990123453921", "phone": "+880 1713-000678",
            "home_address": "Mirpur, Dhaka", "payout_method": "bKash", "payout_account": "01713000678"}


@pytest.mark.parametrize("field,value", [("national_id", "123"), ("phone", "999"),
                                         ("payout_method", "PayPal"), ("home_address", "")])
def test_become_host_validation(client, make_user, login, field, value):
    h = login(make_user("a@x.com"))
    assert client.post("/accounts/become-host", json={**HOST_REQ, field: value}, headers=h).status_code == 422


def test_host_capability_only_after_admin_approval(client, make_user, login):
    user, admin = make_user("a@x.com"), make_user("admin@x.com", is_admin=True)
    h, ha = login(user), login(admin)
    req = client.post("/accounts/become-host", json=HOST_REQ, headers=h).json()
    assert req["national_id_masked"].endswith("3921") and "1990123" not in req["national_id_masked"]
    assert client.post("/accounts/become-host", json=HOST_REQ, headers=h).status_code == 409
    assert client.get("/auth/me", headers=h).json()["is_host"] is False
    client.post(f"/admin/host-requests/{req['id']}/approve", headers=ha)
    assert client.get("/auth/me", headers=h).json()["is_host"] is True


def test_admin_controls_capabilities_and_state(client, make_user, login):
    user, admin = make_user("a@x.com"), make_user("admin@x.com", is_admin=True)
    h, ha = login(user), login(admin)
    r = client.put(f"/admin/users/{user}/capabilities", json={"is_admin": True}, headers=ha)
    assert r.json()["is_admin"] is True
    # an admin cannot lock themselves out
    assert client.put(f"/admin/users/{admin}/capabilities", json={"is_admin": False}, headers=ha).status_code == 409
    assert client.post(f"/admin/users/{admin}/suspend", headers=ha).status_code == 409
    # suspending signs the user out and blocks every action with a clear message
    client.post(f"/admin/users/{user}/suspend", headers=ha)
    assert client.get("/auth/me", headers=h).status_code == 401
    r = client.get("/auth/me", headers={"X-User-Id": str(user)})
    assert r.status_code == 403 and "suspended" in r.json()["detail"]
    client.post(f"/admin/users/{user}/activate", headers=ha)
    assert client.get("/auth/me", headers=login(user)).status_code == 200
    client.post(f"/admin/users/{user}/deactivate", headers=ha)
    assert client.post("/auth/dev-login", json={"user_id": user}).status_code == 403


def test_wallet_opened_and_google_link_shown(client, monkeypatch):
    monkeypatch.setattr(auth_router, "_verify_google",
                        lambda c: {"sub": "g-9", "email": "w@gmail.com", "email_verified": True, "name": "W"})
    token = client.post("/auth/google", json={"credential": "x"}).json()["token"]
    me = client.get("/accounts/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["wallet_balance"] == 0 and me["google_linked"] is True
