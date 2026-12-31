"""F1 · GPU marketplace & compute node management (Member-1)."""
import pytest

from models import Node, Rental, User

NODE = {"gpu_model": "RTX 4090", "vram_gb": 24, "cpu_model": "Ryzen 9 5900X", "cpu_cores": 16,
        "system_ram_gb": 64, "work_path": "D:\\TensorGrid", "free_disk_gb": 200, "python_versions": ["3.11", "3.10"],
        "hourly_rate": 95, "temperature_limit_c": 83}


# ══════════════════════ F1 · Marketplace & nodes ══════════════════════
@pytest.fixture
def two_hosts(client, make_user, login):
    a, b = make_user("hosta@x.com", is_host=True), make_user("hostb@x.com", is_host=True)
    return {"a": login(a), "b": login(b), "r": login(make_user("res@x.com"))}


def test_researcher_cannot_register_nodes(client, two_hosts):
    r = client.post("/nodes", json=NODE, headers=two_hosts["r"])
    assert r.status_code == 403 and "Host capability required" in r.json()["detail"]


def test_register_node_validates_and_issues_key(client, two_hosts):
    h = two_hosts["a"]
    assert client.post("/nodes", json={**NODE, "python_versions": ["2.7"]}, headers=h).status_code == 422
    assert client.post("/nodes", json={**NODE, "vram_gb": 0}, headers=h).status_code == 422
    assert client.post("/nodes", json={**NODE, "hourly_rate": -5}, headers=h).status_code == 422
    r = client.post("/nodes", json=NODE, headers=h)
    assert r.status_code == 201
    node = r.json()
    assert node["status"] == "offline" and node["agent_api_key"].startswith("tg_live_")
    assert node["python_versions"] == ["3.10", "3.11"]
    public = client.get(f"/nodes/{node['id']}", headers=two_hosts["r"]).json()
    assert "agent_api_key" not in public


def test_only_owner_can_edit_or_remove(client, two_hosts):
    nid = client.post("/nodes", json=NODE, headers=two_hosts["a"]).json()["id"]
    assert client.put(f"/nodes/{nid}", json={"hourly_rate": 1}, headers=two_hosts["b"]).status_code == 403
    assert client.delete(f"/nodes/{nid}", headers=two_hosts["b"]).status_code == 403
    assert client.put(f"/nodes/{nid}", json={"hourly_rate": 80}, headers=two_hosts["a"]).json()["hourly_rate"] == 80
    assert client.delete(f"/nodes/{nid}", headers=two_hosts["a"]).status_code == 200
    assert client.get(f"/nodes/{nid}", headers=two_hosts["r"]).status_code == 404


def test_marketplace_filter_and_sort(client, db, two_hosts):
    for gpu, vram, rate in [("RTX 3060", 12, 30), ("RTX 4090", 24, 95), ("RTX 4080", 16, 72)]:
        client.post("/nodes", json={**NODE, "gpu_model": gpu, "vram_gb": vram, "hourly_rate": rate},
                    headers=two_hosts["a"])
    db.query(Node).filter(Node.gpu_model != "RTX 3060").update({Node.status: "online"})
    db.commit()
    h = two_hosts["r"]
    names = lambda r: [n["gpu_model"] for n in r.json()]  # noqa: E731
    assert names(client.get("/nodes", headers=h)) == ["RTX 3060", "RTX 4080", "RTX 4090"]
    assert names(client.get("/nodes?sort=vram_desc", headers=h)) == ["RTX 4090", "RTX 4080", "RTX 3060"]
    assert names(client.get("/nodes?min_vram=16&max_price=80", headers=h)) == ["RTX 4080"]
    assert names(client.get("/nodes?online_only=true", headers=h)) == ["RTX 4080", "RTX 4090"]
    assert client.get("/nodes?sort=bogus", headers=h).status_code == 422


def test_host_reputation_in_marketplace(client, db, two_hosts):
    nid = client.post("/nodes", json=NODE, headers=two_hosts["a"]).json()["id"]
    db.query(Node).filter(Node.id == nid).update({Node.sessions_count: 20, Node.interrupted_count: 1})
    db.commit()
    node = client.get(f"/nodes/{nid}", headers=two_hosts["r"]).json()
    assert node["host_reliability"] == 95.0 and node["host_sessions"] == 20


def test_cannot_remove_node_with_open_rental_and_history_is_kept(client, db, two_hosts):
    nid = client.post("/nodes", json=NODE, headers=two_hosts["a"]).json()["id"]
    renter = db.query(User).filter(User.email == "res@x.com").one()
    rental = Rental(node_id=nid, renter_id=renter.id, hours=2, locked_rate=95, max_cost=190, status="active")
    db.add(rental)
    db.commit()
    assert client.delete(f"/nodes/{nid}", headers=two_hosts["a"]).status_code == 409
    rental.status = "completed"
    db.commit()
    assert client.delete(f"/nodes/{nid}", headers=two_hosts["a"]).status_code == 200
    db.expire_all()
    kept = db.get(Node, nid)
    assert kept.status == "removed" and kept.agent_api_key is None      # past billing still points at it
    assert client.get("/nodes/mine", headers=two_hosts["a"]).json() == []
