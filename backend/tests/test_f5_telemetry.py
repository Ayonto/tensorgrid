"""F5 · Worker agent heartbeats, node state and host telemetry views."""
from datetime import datetime, timedelta

import pytest

import node_health
from models import Job, Node, NodeTelemetry, Rental

REPORT = {"gpu_util_pct": 40, "vram_used_gb": 6.5, "vram_total_gb": 24, "gpu_temp_c": 61,
          "cpu_util_pct": 22, "ram_used_gb": 18, "ram_total_gb": 64, "simulated": False,
          "gpu_name": "NVIDIA GeForce RTX 4090", "cuda_version": "12.4", "driver_version": "551.86"}


@pytest.fixture
def setup(db, make_user, login):
    host = make_user("host@x.com", is_host=True)
    other = make_user("other@x.com", is_host=True)
    renter = make_user("renter@x.com")
    node = Node(host_id=host, gpu_model="RTX 4090", vram_gb=24, cpu_model="Ryzen 9", cpu_cores=16,
                system_ram_gb=64, python_versions=["3.11"], hourly_rate=95, temperature_limit_c=83,
                status="offline", agent_api_key="tg_live_test0001")
    db.add(node)
    db.commit()
    return {"node": node.id, "key": {"X-Agent-Key": "tg_live_test0001"}, "host": login(host),
            "other": login(other), "renter_id": renter, "renter": login(renter)}


def beat(client, s, **change):
    return client.post("/agent/heartbeat", json={**REPORT, **change}, headers=s["key"])


def status_of(db, node_id):
    db.expire_all()
    return db.get(Node, node_id).status


def test_heartbeat_needs_the_node_key(client, setup):
    assert client.post("/agent/heartbeat", json=REPORT).status_code == 401
    assert client.post("/agent/heartbeat", json=REPORT, headers={"X-Agent-Key": "nope"}).status_code == 401


def test_first_report_brings_node_online_and_records_versions(client, db, setup):
    r = beat(client, setup)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "online" and r.json()["report_every_seconds"] == 10
    db.expire_all()
    node = db.get(Node, setup["node"])
    assert node.status == "online" and node.cuda_version == "12.4" and node.driver_version == "551.86"
    assert db.query(NodeTelemetry).count() == 1


def test_report_values_are_validated(client, setup):
    assert beat(client, setup, gpu_util_pct=130).status_code == 422
    assert beat(client, setup, vram_total_gb=0).status_code == 422
    r = client.post("/agent/heartbeat", json={k: v for k, v in REPORT.items() if k != "simulated"},
                    headers=setup["key"])
    assert r.status_code == 422            # every report must say whether it is simulated


def test_hot_gpu_throttles_and_recovers(client, db, setup):
    assert beat(client, setup, gpu_temp_c=85).json()["status"] == "throttled"
    assert beat(client, setup, gpu_temp_c=70).json()["status"] == "online"


def test_active_rental_makes_node_busy(client, db, setup):
    db.add(Rental(node_id=setup["node"], renter_id=setup["renter_id"], hours=2, locked_rate=95, max_cost=190,
                  status="active"))
    db.commit()
    assert beat(client, setup).json()["status"] == "busy"


def test_flagged_node_stays_flagged(client, db, setup):
    db.get(Node, setup["node"]).status = "flagged"
    db.commit()
    assert beat(client, setup).json()["status"] == "flagged"


def test_missed_reports_mark_node_offline(client, db, setup):
    beat(client, setup)
    assert node_health.mark_offline(db, datetime.utcnow() + timedelta(seconds=20)) == []
    assert node_health.mark_offline(db, datetime.utcnow() + timedelta(seconds=31)) == [setup["node"]]
    assert status_of(db, setup["node"]) == "offline"


def test_node_that_never_reported_goes_offline(db, setup):
    db.get(Node, setup["node"]).status = "online"      # e.g. set by hand before the agent existed
    db.commit()
    assert node_health.mark_offline(db) == [setup["node"]]


def test_old_reports_are_pruned(client, db, setup):
    db.add(NodeTelemetry(node_id=setup["node"], reported_at=datetime.utcnow() - timedelta(hours=30),
                         **{k: v for k, v in REPORT.items() if k not in ("cuda_version", "driver_version")}))
    db.commit()
    beat(client, setup)
    db.expire_all()
    assert db.query(NodeTelemetry).count() == 1


def test_host_sees_own_nodes_with_latest_values(client, setup):
    beat(client, setup, simulated=True)
    r = client.get("/telemetry/nodes", headers=setup["host"])
    assert r.status_code == 200
    node = r.json()["nodes"][0]
    assert node["status"] == "online" and node["latest"]["simulated"] is True
    assert node["latest"]["gpu_temp_c"] == 61 and node["agent_api_key"] == "tg_live_test0001"
    assert client.get("/telemetry/nodes", headers=setup["other"]).json()["nodes"] == []
    assert client.get("/telemetry/nodes", headers=setup["renter"]).status_code == 403


def test_node_history(client, db, setup):
    for i in range(5):
        beat(client, setup, gpu_util_pct=10 * i)
    r = client.get(f"/telemetry/nodes/{setup['node']}?minutes=15", headers=setup["host"])
    assert r.status_code == 200
    body = r.json()
    assert [p["gpu_util_pct"] for p in body["history"]] == [0, 10, 20, 30, 40]
    assert body["node"]["latest"]["gpu_util_pct"] == 40
    assert client.get(f"/telemetry/nodes/{setup['node']}", headers=setup["other"]).status_code == 404


def test_long_history_is_thinned(db, client, setup):
    now = datetime.utcnow()
    base = {k: v for k, v in REPORT.items() if k not in ("cuda_version", "driver_version")}
    db.add_all([NodeTelemetry(node_id=setup["node"], reported_at=now - timedelta(seconds=5 * i), **base)
                for i in range(600)])
    db.commit()
    hist = client.get(f"/telemetry/nodes/{setup['node']}?minutes=60", headers=setup["host"]).json()["history"]
    assert 200 <= len(hist) <= 241           # 600 reports thinned to at most 240 (+ the newest)


# ── jobs handed to the agent ──
@pytest.fixture
def queued_job(db, setup):
    rental = Rental(node_id=setup["node"], renter_id=setup["renter_id"], hours=2, locked_rate=95, max_cost=190,
                    status="active", ends_at=datetime.utcnow() + timedelta(hours=2))
    db.add(rental)
    db.flush()
    job = Job(rental_id=rental.id, user_id=setup["renter_id"], name="resnet-test", entry_command="python train.py",
              workspace_drive_folder="folder123", python_version="3.11", status="queued")
    db.add(job)
    db.commit()
    return job.id


def test_agent_takes_queued_job_once(client, db, setup, queued_job):
    beat(client, setup)
    r = client.get("/agent/jobs/next?protocol=2", headers=setup["key"])
    job = r.json()["job"]
    assert job["id"] == queued_job and job["entry_command"] == "python train.py" and job["has_workspace"]
    assert job["output_dir"] == "outputs"
    db.expire_all()
    assert db.get(Job, queued_job).status == "running"
    assert client.get("/agent/jobs/next?protocol=2", headers=setup["key"]).json()["job"] is None


def test_throttled_node_gets_no_jobs(client, setup, queued_job):
    beat(client, setup, gpu_temp_c=90)
    assert client.get("/agent/jobs/next?protocol=2", headers=setup["key"]).json()["job"] is None


def test_finish_job(client, db, setup, queued_job):
    beat(client, setup)
    client.get("/agent/jobs/next?protocol=2", headers=setup["key"])
    r = client.post(f"/agent/jobs/{queued_job}/finish", json={"status": "completed", "exit_code": 0},
                    headers=setup["key"])
    assert r.status_code == 200 and r.json()["status"] == "completed"
    db.expire_all()
    assert db.get(Job, queued_job).finished_at is not None
    # reporting again does not overwrite the final state
    again = client.post(f"/agent/jobs/{queued_job}/finish", json={"status": "failed"}, headers=setup["key"])
    assert again.json()["status"] == "completed"


def test_job_stopped_by_sandbox_keeps_its_state(client, db, setup, queued_job):
    beat(client, setup)
    client.get("/agent/jobs/next?protocol=2", headers=setup["key"])
    db.get(Job, queued_job).status = "stopped"           # what POST /agent/violations does at the limit
    db.commit()
    r = client.post(f"/agent/jobs/{queued_job}/finish", json={"status": "failed"}, headers=setup["key"])
    assert r.status_code == 200 and r.json()["status"] == "stopped"


def test_finish_rejects_jobs_on_other_nodes(client, db, setup, queued_job):
    db.add(Node(host_id=1, gpu_model="RTX 3060", vram_gb=12, cpu_model="i5", cpu_cores=6, system_ram_gb=16,
                python_versions=["3.11"], hourly_rate=30, status="online", agent_api_key="tg_live_other"))
    db.commit()
    r = client.post(f"/agent/jobs/{queued_job}/finish", json={"status": "completed"},
                    headers={"X-Agent-Key": "tg_live_other"})
    assert r.status_code == 404
