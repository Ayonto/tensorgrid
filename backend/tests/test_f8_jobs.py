"""F8 integration boundaries: F11 time, F5 dispatch, F3 stop and F6 result handoff."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier

import pytest

import drive
from job_execution import expire_jobs
from models import DriveConnection, Job, JobRun, Node, Rental, Wallet, Workspace

NEXT = "/agent/jobs/next?protocol=2"
REPORT = dict(gpu_util_pct=5, vram_used_gb=1, vram_total_gb=4, gpu_temp_c=40,
              cpu_util_pct=8, ram_used_gb=1, ram_total_gb=8, simulated=False)


@pytest.fixture
def project(client, db, make_user, login, monkeypatch):
    owner = make_user("owner@x.com")
    host = make_user("host@x.com", is_host=True)
    agent = {"X-Agent-Key": "worker"}
    node = Node(host_id=host, gpu_model="GPU", vram_gb=4, cpu_model="CPU", cpu_cores=4,
                system_ram_gb=8, python_versions=["3.11"], hourly_rate=50, agent_api_key="worker")
    db.add(node)
    db.flush()
    rental = Rental(node_id=node.id, renter_id=owner, hours=1, locked_rate=50, max_cost=50,
                    status="active", started_at=datetime.utcnow(), ends_at=datetime.utcnow() + timedelta(hours=1))
    db.add(rental)
    db.add(DriveConnection(user_id=owner, refresh_token_enc="unused"))
    db.add(Workspace(user_id=owner, name="Research", drive_folder_id="project"))
    db.query(Wallet).filter_by(user_id=owner).one().balance = 200
    db.commit()
    assert client.post("/agent/heartbeat", headers=agent, json=REPORT).status_code == 200
    files = [{"path": p, "copyable": True} for p in ("src/train model.py", "deps.txt")]
    monkeypatch.setattr(drive.Drive, "walk", lambda self, folder: (files, False))
    spec = dict(rental_id=rental.id, name="Regression", entry_command='python "src/train model.py"',
                arguments='--label "a b"', python_version="3.11", workspace_drive_folder="project",
                dependency_file="deps.txt", output_dir="run/out", checkpoint_dir="run/checkpoints")
    return login(owner), login(host), agent, rental, spec


@pytest.mark.parametrize("change", [
    {"output_dir": "../../other"}, {"checkpoint_dir": "D:/data"}, {"output_dir": "run"},
    {"checkpoint_dir": ".venv/scripts"}, {"python_version": "3.12"}, {"entry_command": "python missing.py"},
    {"entry_command": "sh trainer.sh"}, {"dependency_file": "missing.txt"}, {"arguments": '"open'},
    {"workspace_drive_folder": "private"}, {"output_dir": "deps.txt/results"}, {"name": "  "},
])
def test_invalid_jobs_never_enter_queue(client, db, project, change):
    owner, _, _, _, spec = project
    assert client.post("/jobs", headers=owner, json={**spec, **change}).status_code in (404, 422)
    assert not db.query(Job).count()


def test_rental_and_real_worker_required(client, db, project):
    owner, other, agent, rental, spec = project
    assert client.get("/jobs/rentals", headers=other).json()["rentals"] == []
    assert client.post("/jobs", headers=other, json=spec).status_code == 404
    draft = client.post("/jobs", headers=owner, json={**spec, "as_draft": True}).json()
    client.post("/agent/heartbeat", headers=agent, json={**REPORT, "simulated": True})
    assert client.post("/jobs", headers=owner, json=spec).status_code == 409
    assert client.post(f"/jobs/{draft['id']}/launch", headers=owner).status_code == 409
    client.post("/agent/heartbeat", headers=agent, json=REPORT)
    rental.ends_at = datetime.utcnow() - timedelta(seconds=1)
    db.commit()
    assert client.post("/jobs", headers=owner, json=spec).status_code == 409
    assert client.get("/jobs/rentals", headers=owner).json()["rentals"] == []
    assert client.post(f"/jobs/{draft['id']}/launch", headers=owner).status_code == 409
    assert client.get(NEXT, headers=agent).json()["job"] is None


def test_claim_logs_cancellation_and_queue_order(client, project):
    owner, other, agent, rental, spec = project
    first = client.post("/jobs", headers=owner, json=spec).json()
    second = client.post("/jobs", headers=owner, json=spec).json()
    assert first["status"] == "queued"
    assert client.get("/agent/jobs/next", headers=agent).json()["job"] is None
    client.post("/agent/heartbeat", headers=agent, json={**REPORT, "simulated": True})
    assert client.get(NEXT, headers=agent).json()["job"] is None
    client.post("/agent/heartbeat", headers=agent, json=REPORT)
    claim = client.get(NEXT, headers=agent).json()["job"]
    assert claim["id"] == first["id"] and claim["dependency_file"] == "deps.txt"
    assert client.get(NEXT, headers=agent).json()["job"] is None
    path = f"/jobs/{first['id']}"
    assert client.post(path + "/stop", headers=other).status_code == 404
    assert client.post("/agent" + path + "/control", headers=other).status_code == 401
    log = {"sequence": 1, "stream": "stderr", "content": "error\n"}
    for _ in range(2):
        assert client.post("/agent" + path + "/logs", headers=agent, json=log).status_code == 200
    assert client.get(path + "/logs", headers=other).status_code == 404
    assert len(client.get(path + "/logs", headers=owner).json()["chunks"]) == 1
    stopped = client.post(path + "/stop?outcome=completed", headers=owner).json()
    assert stopped["status"] == "running" and stopped["stop_requested"]
    assert client.post("/agent" + path + "/control", headers=agent).json()["action"] == "stopped"
    assert client.delete("/drive/connection", headers=owner).status_code == 409
    assert client.post("/agent" + path + "/finish", headers=agent, json={"status": "stopped"}).json()["status"] == "stopped"
    assert client.get(NEXT, headers=agent).json()["job"]["id"] == second["id"]


def test_expiry_extension_and_worker_loss(client, db, project, fund_existing_rental):
    owner, _, agent, rental, spec = project
    fund_existing_rental(rental)
    running = client.post("/jobs", headers=owner, json=spec).json()["id"]
    queued = client.post("/jobs", headers=owner, json=spec).json()["id"]
    assert client.get(NEXT, headers=agent).json()["job"]["id"] == running
    path = f"/agent/jobs/{running}/control"
    before = client.post(path, headers=agent).json()["remaining_seconds"]
    assert client.post(f"/rentals/{rental.id}/extend", headers=owner, json={"hours": 1}).status_code == 200
    assert client.post(path, headers=agent).json()["remaining_seconds"] > before + 3500
    rental.ends_at = datetime.utcnow() - timedelta(seconds=1)
    db.commit()
    assert client.post(path, headers=agent).json()["action"] == "interrupted"
    assert client.post(f"/rentals/{rental.id}/extend", headers=owner, json={"hours": 1}).status_code == 409
    expire_jobs(db, datetime.utcnow())
    assert db.get(Job, queued).status == "interrupted"
    assert db.get(Job, running).status == "running"  # still allowed to upload
    expire_jobs(db, datetime.utcnow() + timedelta(minutes=1))
    assert db.get(Job, running).status == "interrupted"
    assert db.get(JobRun, running).active_node_id is None


def test_cancel_queued_job_never_starts(client, project):
    owner, _, agent, _, spec = project
    job = client.post("/jobs", headers=owner, json=spec).json()
    response = client.post(f"/jobs/{job['id']}/stop", headers=owner).json()
    assert response["status"] == "stopped" and not response["started_at"]
    assert client.get(NEXT, headers=agent).json()["job"] is None


def test_concurrent_claims_allow_one_run_per_node(client, db, project):
    owner, _, agent, _, spec = project
    first = client.post("/jobs", headers=owner, json=spec).json()
    client.post("/jobs", headers=owner, json=spec)
    start = Barrier(4)

    def claim(_):
        start.wait(timeout=5)
        return client.get(NEXT, headers=agent).json()["job"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        claims = list(pool.map(claim, range(4)))
    assert [job["id"] for job in claims if job] == [first["id"]]
    assert db.query(Job).filter_by(status="queued").count() == 1
    assert db.query(JobRun).filter(JobRun.active_node_id.isnot(None)).count() == 1


def test_recover_after_report_gap(client, db, project, fund_existing_rental, monkeypatch):
    from billing import report_timeout
    from models import JobOutput
    from node_health import mark_offline

    owner, other, agent, rental, spec = project
    fund_existing_rental(rental)
    jid = client.post("/jobs", headers=owner, json=spec).json()["id"]
    assert client.get(NEXT, headers=agent).json()["job"]["id"] == jid
    db.add(JobOutput(job_id=jid, kind="checkpoint", path="run/checkpoints/model.pt",
                     drive_file_id="saved", size_bytes=42))
    db.commit()
    mark_offline(db, datetime.utcnow() + report_timeout() + timedelta(seconds=2))
    db.expire_all()
    assert db.get(Job, jid).status == rental.status == "interrupted"
    assert rental.actual_cost == 0
    assert db.query(Wallet).filter_by(user_id=rental.renter_id).one().reserved == 0
    node = db.get(Node, rental.node_id)
    assert node.sessions_count == node.interrupted_count == 1
    path = f"/jobs/{jid}/recovery"
    assert client.get(path, headers=other).status_code == 404
    monkeypatch.setattr(drive.Drive, "get", lambda *args: {"trashed": True})
    assert client.get(path, headers=owner).json()["checkpoint"] is None
    monkeypatch.setattr(drive.Drive, "get", lambda *args: {"size": "42"})
    backup = Node(host_id=node.host_id, gpu_model="GPU", vram_gb=4, cpu_model="CPU", cpu_cores=4,
                  system_ram_gb=8, python_versions=["3.11"], hourly_rate=50, agent_api_key="backup")
    db.add(backup)
    db.flush()
    target = Rental(node_id=backup.id, renter_id=rental.renter_id, hours=1, locked_rate=50, max_cost=50,
                    status="active", started_at=datetime.utcnow(), ends_at=datetime.utcnow() + timedelta(hours=1))
    db.add(target)
    db.commit()
    worker = {"X-Agent-Key": "backup"}
    client.post("/agent/heartbeat", headers=worker, json=REPORT)
    options = client.get(path, headers=owner).json()
    assert options["rentals"][0]["id"] == target.id
    url = f"/jobs/{jid}/resume?rental_id={target.id}&checkpoint_id={options['checkpoint_id']}"
    child = client.post(url, headers=owner).json()["id"]
    assert client.post(url, headers=owner).status_code == 409
    assert client.delete(f"/jobs/{child}", headers=owner).status_code == 409
    assert client.get(path, headers=owner).json()["replacement_id"] == child
    assert client.get(NEXT, headers=worker).json()["job"]["id"] == child
    monkeypatch.setattr(drive.Drive, "walk", lambda *args: ([], False))
    monkeypatch.setattr(drive, "sign", lambda *args: "signed")
    manifest = client.get(f"/agent/jobs/{child}/files", headers=worker).json()
    assert manifest["files"][0]["id"] == "saved"
    assert manifest["files"][0]["path"] == manifest["resume_path"]
    result = client.post(f"/agent/jobs/{child}/finish", headers=worker,
                         json={"status": "completed", "exit_code": 0})
    assert result.json()["status"] == "completed"
    outcome = client.get(path, headers=owner).json()
    assert outcome["status"] == "completed" and outcome["finished_at"]


@pytest.mark.parametrize("event", ["complete", "cancel", "late_finish", "stale_control", "heartbeat", "sweep"])
def test_outage_cannot_be_hidden_by_late_requests(client, db, project, fund_existing_rental, event):
    from models import NodeTelemetry, Transaction
    from node_health import mark_offline

    owner, _, agent, rental, spec = project
    fund_existing_rental(rental)
    jid = client.post("/jobs", headers=owner, json=spec).json()["id"]
    assert client.get(NEXT, headers=agent).json()["job"]["id"] == jid
    now = datetime.utcnow()
    rental.started_at = now - timedelta(minutes=30)
    cutoff = rental.started_at + timedelta(minutes=18)
    db.get(Job, jid).started_at = rental.started_at
    db.get(JobRun, jid).last_contact = cutoff + timedelta(seconds=1)
    db.query(NodeTelemetry).update({"reported_at": cutoff})
    if event in ("stale_control", "heartbeat", "sweep"):
        # The telemetry thread can survive a crashed execution thread.
        db.add(NodeTelemetry(node_id=rental.node_id, reported_at=now, **REPORT))
    db.commit()
    if event == "stale_control":
        response = client.post(f"/agent/jobs/{jid}/control", headers=agent)
        assert response.json()["action"] == "interrupted"
    elif event == "heartbeat":
        client.post("/agent/heartbeat", headers=agent, json=REPORT)
    elif event == "sweep":
        expire_jobs(db, now)
    elif event == "late_finish":
        response = client.post(f"/agent/jobs/{jid}/finish", headers=agent, json={"status": "completed", "exit_code": 0})
        assert response.json()["status"] == "interrupted"
    else:
        assert client.post(f"/rentals/{rental.id}/{event}", headers=owner).json()["status"] == "interrupted"
    db.expire_all()
    assert rental.status == "interrupted" and rental.used_minutes == 18 and rental.actual_cost == 15
    assert db.get(Job, jid).finished_at == cutoff and db.get(Job, jid).status == "interrupted"
    assert db.get(JobRun, jid).active_node_id is None
    mark_offline(db, now)
    assert db.query(Transaction).filter_by(type="refund").one().amount == 35
    assert client.get(f"/jobs/{jid}/studio", headers=owner).json()["rental"]["refund"] == 35
    assert db.query(Transaction).filter_by(type="earning").one().amount == 15
    node = client.get(f"/nodes/{rental.node_id}", headers=owner).json()
    assert node["host_reliability"] == 0 and node["host_sessions"] == 1


def test_checkpoint_skips_inaccessible_files_and_rechecks_before_resume(client, db, project, monkeypatch):
    from models import JobOutput
    owner, other, agent, rental, spec = project
    jid = client.post("/jobs", headers=owner, json=spec).json()["id"]
    db.get(Job, jid).status = "interrupted"
    for name in ("old", "latest", "wrongsize", "blocked", "trashed", "missing"):
        db.add(JobOutput(job_id=jid, kind="checkpoint", path="checkpoints/" + name,
                         drive_file_id=name, size_bytes=42))
    db.commit()
    files = {"blocked": {"size": "42", "capabilities": {"canDownload": False}}, "trashed": {"trashed": True},
             "wrongsize": {"size": "10"}, "latest": {"size": "42"}, "old": {"size": "42"}}
    def lookup(self, item, fields):
        if item not in files:
            raise drive.DriveError(404, "Deleted")
        return files[item]
    monkeypatch.setattr(drive.Drive, "get", lookup)
    options = client.get(f"/jobs/{jid}/recovery", headers=owner).json()
    assert options["checkpoint"] == "checkpoints/latest" and not options["rentals"]
    url = f"/jobs/{jid}/resume?rental_id={rental.id}&checkpoint_id={options['checkpoint_id']}"
    assert client.post(url, headers=other).status_code == 404
    assert "different node" in client.post(url, headers=owner).json()["detail"]
    del files["latest"]
    assert "changed" in client.post(url, headers=owner).json()["detail"]
    assert db.query(Job).count() == 1
