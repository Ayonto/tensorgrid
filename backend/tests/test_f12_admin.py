"""Admin integration tests using the shared isolated SQLite API fixtures."""
import pytest

from test_f1_nodes import NODE
from test_f2_accounts import HOST_REQ
from test_f8_jobs import project  # noqa: F401


@pytest.fixture
def admin(make_user, login):
    return login(make_user("reviewer@example.org", is_admin=True))


def test_access_review_and_registration(client, login, make_user, admin):
    uid = make_user("applicant@example.org")
    user = login(uid)
    assert client.get("/admin/overview").status_code == 401
    for route in ("overview", "users", "nodes", "jobs", "host-requests", "complaints", "audit",
                  f"users/{uid}", f"users/{uid}/transactions"):
        assert client.get("/admin/" + route, headers=user).status_code == 403
    assert client.post("/nodes", headers=user, json=NODE).status_code == 403
    req = client.post("/accounts/become-host", headers=user, json=HOST_REQ).json()
    url = f"/admin/host-requests/{req['id']}"
    assert client.get("/admin/overview", headers=admin).json()["pending_host_requests"] == 1
    assert HOST_REQ["national_id"] not in client.get("/admin/host-requests", headers=admin).text
    assert client.post(url + "/identity", headers=user).status_code == 403
    identity = client.post(url + "/identity", headers=admin)
    assert identity.headers["cache-control"] == "no-store"
    assert identity.json()["national_id"] == HOST_REQ["national_id"]
    assert client.post(url + "/approve", headers=admin).status_code == 200
    assert client.post(url + "/identity", headers=admin).status_code == 409
    result = client.post("/nodes", headers=user, json=NODE)
    assert result.status_code == 201
    nodes = client.get("/admin/nodes?status=offline", headers=admin).json()
    assert nodes[0]["id"] == result.json()["id"]
    assert "agent_api_key" not in nodes[0]
    events = client.get("/admin/audit", headers=admin)
    assert [e["action"] for e in events.json()] == ["approve", "reveal_nid"]
    assert HOST_REQ["national_id"] not in events.text


def test_job_and_billing_history(client, project, admin, fund_existing_rental):
    owner, _, _, rental, spec = project
    fund_existing_rental(rental)
    assert client.post("/jobs", headers=owner, json={}).status_code == 422
    job = client.post("/jobs", headers=owner, json=spec).json()
    url = f"/admin/users/{rental.renter_id}"
    assert client.get(url, headers=owner).status_code == 403
    for row in (client.get(url, headers=admin).json()["jobs"][0],
                client.get("/admin/jobs?status=queued", headers=admin).json()[0]):
        assert row["id"] == job["id"] and row["status"] == "queued"
        assert row["node_id"] == rental.node_id
    txn = client.get(url + "/transactions", headers=admin).json()[0]
    assert txn["rental_id"] == rental.id and txn["type"] == "escrow"
    assert txn["amount"] == -float(rental.max_cost)
    assert client.get("/admin/users/99999", headers=admin).status_code == 404


@pytest.mark.parametrize("host", [True, False])
def test_complaint_review(client, make_user, login, admin, host):
    user = login(make_user("sender@example.org", is_host=host))
    assert client.post("/complaints", headers=user, json={"subject": " "}).status_code == 422
    report = client.post("/complaints", headers=user, json={"subject": "Missing payout"}).json()
    url = f"/admin/complaints/{report['id']}/resolve"
    assert client.post(url, headers=user).status_code == 403
    assert client.get("/admin/overview", headers=admin).json()["open_complaints"] == 1
    assert client.post(url, headers=admin).json()["status"] == "resolved"
    assert client.post(url, headers=admin).status_code == 409
    assert client.get("/complaints", headers=user).json()[0]["resolved_at"]
    assert client.get("/admin/audit", headers=admin).json()[0]["action"] == "resolve"


def test_account_actions_and_session_revocation(client, admin, make_user, login):
    uid = make_user("candidate@example.org")
    user = login(uid)
    req = client.post("/accounts/become-host", headers=user, json=HOST_REQ).json()
    url = f"/admin/users/{uid}"
    assert client.post(f"/admin/host-requests/{req['id']}/reject", headers=admin,
                       json={"reason": "Missing details"}).status_code == 200
    assert client.put(url + "/capabilities", headers=admin, json={"is_host": True}).json()["is_host"]
    for action in ("suspend", "activate", "deactivate"):
        assert client.post(url + "/" + action, headers=admin).status_code == 200
        assert client.get("/auth/me", headers=user).status_code == 401
    audit = client.get("/admin/audit", headers=admin).json()
    assert [e["action"].split()[0] for e in audit] == [
        "deactivate", "activate", "suspend", "capabilities", "reject"]


def test_openapi_admin_auth(client):
    schema = client.get("/openapi.json").json()
    for path, routes in schema["paths"].items():
        if path.startswith("/admin/"):
            for operation in routes.values():
                assert {"HTTPBearer": []} in operation["security"]
                assert "403" in operation["responses"]
