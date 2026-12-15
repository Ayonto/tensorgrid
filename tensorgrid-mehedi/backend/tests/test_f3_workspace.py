"""F3 · Workspace isolation, platform side (Member-2). The sandbox itself is tested in agent/."""
from datetime import datetime

import pytest

from models import Job, Node, Rental


def _node(db, host_id, key):
    n = Node(host_id=host_id, gpu_model="RTX 4090", vram_gb=24, cpu_model="Ryzen", cpu_cores=16,
             system_ram_gb=64, python_versions=["3.11"], hourly_rate=95, status="busy", agent_api_key=key)
    db.add(n)
    db.flush()
    return n


@pytest.fixture
def running_job(db, make_user):
    host, other_host = make_user("host@x.com", is_host=True), make_user("other@x.com", is_host=True)
    renter = make_user("res@x.com")
    node = _node(db, host, "tg_live_node_a")
    _node(db, other_host, "tg_live_node_b")
    rental = Rental(node_id=node.id, renter_id=renter, hours=2, locked_rate=95, max_cost=190,
                    status="active", started_at=datetime.utcnow())
    db.add(rental)
    db.flush()
    job = Job(rental_id=rental.id, user_id=renter, name="resnet", entry_command="python train.py", status="running")
    db.add(job)
    db.commit()
    return {"key": {"X-Agent-Key": "tg_live_node_a"}, "other_key": {"X-Agent-Key": "tg_live_node_b"},
            "job_id": job.id, "host": host, "other_host": other_host, "renter": renter}


BLOCKED = {"operation": "open", "attempted_path": "C:/Users/host/Documents/notes.txt",
           "reason": "absolute path outside the workspace"}


def test_agent_needs_a_valid_key(client, running_job):
    assert client.post("/agent/violations", json=BLOCKED).status_code == 401
    assert client.post("/agent/violations", json=BLOCKED, headers={"X-Agent-Key": "bad"}).status_code == 401


def test_agent_cannot_report_for_a_job_on_another_node(client, running_job):
    r = client.post("/agent/violations", json={**BLOCKED, "job_id": running_job["job_id"]},
                    headers=running_job["other_key"])
    assert r.status_code == 404


def test_repeated_violations_stop_the_job(client, db, running_job):
    for i in range(1, 4):
        r = client.post("/agent/violations", json={**BLOCKED, "job_id": running_job["job_id"]},
                        headers=running_job["key"]).json()
        assert r["violation_count"] == i and r["stop_job"] is (i == 3)
    assert db.get(Job, running_job["job_id"]).status == "stopped"


def test_violations_visible_only_to_node_host_and_job_owner(client, running_job, login):
    client.post("/agent/violations", json={**BLOCKED, "job_id": running_job["job_id"]}, headers=running_job["key"])
    host_view = client.get("/workspace/violations", headers=login(running_job["host"])).json()
    assert host_view["max_violations"] == 3 and len(host_view["items"]) == 1
    assert host_view["items"][0]["as_host"] is True
    researcher_view = client.get("/workspace/violations", headers=login(running_job["renter"])).json()
    assert len(researcher_view["items"]) == 1 and researcher_view["items"][0]["as_host"] is False
    assert client.get("/workspace/violations", headers=login(running_job["other_host"])).json()["items"] == []


def test_removed_node_key_is_rejected(client, db, running_job):
    db.query(Node).filter(Node.agent_api_key == running_job["key"]["X-Agent-Key"]).update({Node.status: "removed"})
    db.commit()
    assert client.post("/agent/violations", json=BLOCKED, headers=running_job["key"]).status_code == 401
