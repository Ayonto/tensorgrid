"""F9: real router, ownership, billing boundaries, status changes, log and file history."""
from datetime import datetime, timedelta

import pytest

from models import Job, JobLog, JobOutput, Node, NodeTelemetry, Rental, Wallet


@pytest.fixture
def run(db, login, make_user):
    owner = make_user("researcher@studio.test")
    host = make_user("host@studio.test", is_host=True)
    node = Node(host_id=host, gpu_model="GPU", vram_gb=8, cpu_model="CPU", cpu_cores=8, system_ram_gb=16,
                python_versions=["3.11"], agent_api_key="host-key", status="busy", hourly_rate=175)
    db.add(node)
    db.flush()
    start = datetime.utcnow() - timedelta(minutes=23)
    rental = Rental(node_id=node.id, renter_id=owner, hours=2, locked_rate=95, max_cost=190,
                    status="active", started_at=start, ends_at=start + timedelta(hours=2))
    db.add(rental)
    db.flush()
    job = Job(rental_id=rental.id, user_id=owner, status="running", name="Run",
              started_at=start + timedelta(minutes=5), entry_command="python train.py",
              output_dir="custom/out", checkpoint_dir="custom/model")
    db.add(job)
    db.commit()
    return login(owner), login(host), rental, job


def report(db, rental, at, *, simulated=False, temperature=54):
    db.add(NodeTelemetry(node_id=rental.node_id, reported_at=at, simulated=simulated, gpu_util_pct=71,
                         vram_used_gb=2.8, vram_total_gb=8, gpu_temp_c=temperature,
                         cpu_util_pct=10, ram_used_gb=4.5, ram_total_gb=16))
    db.commit()


def test_studio_is_private_and_uses_only_job_reports(client, db, run):
    owner, host, rental, job = run
    url = f"/jobs/{job.id}/studio"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=host).status_code == 404
    assert client.get(url, headers={"X-Agent-Key": "host-key"}).status_code == 401
    assert client.get(url, headers=owner).json()["rental"]["billing"] is None
    report(db, rental, job.started_at - timedelta(seconds=1))
    assert client.get(url, headers=owner).json()["telemetry"] is None
    report(db, rental, job.started_at, simulated=True)
    response = client.get(url, headers=owner)
    assert "host-key" not in response.text and "agent_api_key" not in response.text
    data = response.json()
    assert data["telemetry"]["simulated"] is True
    assert data["rental"]["billing"]["minutes"] == 4
    report(db, rental, job.started_at + timedelta(minutes=5, seconds=45))
    data = client.get(url, headers=owner).json()
    assert data["telemetry"]["gpu_util_pct"] == 71 and not data["telemetry"]["simulated"]
    assert data["telemetry"]["ram_used_gb"] == 4.5
    bill = data["rental"]["billing"]
    assert not bill["settled"] and bill["minutes"] == 10 and bill["amount"] == 15.83
    assert db.query(Wallet).filter_by(user_id=rental.renter_id).one().balance == 0


def test_studio_historical_snapshot_ignores_later_jobs_and_uses_settlement(client, db, run):
    owner, _, rental, job = run
    job.status = "completed"
    job.finished_at = job.started_at + timedelta(minutes=6)
    report(db, rental, job.finished_at, temperature=48)
    report(db, rental, job.finished_at + timedelta(seconds=1), temperature=90)
    url = f"/jobs/{job.id}/studio"
    data = client.get(url, headers=owner).json()
    assert data["telemetry"]["gpu_temp_c"] == 48
    assert data["rental"]["billing"]["minutes"] == 11
    rental.status, rental.used_minutes, rental.actual_cost = "completed", 12, 19
    db.commit()
    assert client.get(url, headers=owner).json()["rental"]["billing"] == {
        "settled": True, "minutes": 12, "amount": 19}


def test_history_includes_only_own_files_and_all_log_pages(client, db, run):
    owner, host, rental, job = run
    job.status, job.finished_at = "interrupted", datetime.utcnow()
    for i in range(30):
        db.add(Job(user_id=job.user_id, rental_id=rental.id, name=str(i), entry_command="python train.py"))
    db.flush()
    for i, (kind, path) in enumerate([("output", "custom/out/results.csv"), ("checkpoint", "custom/model/a.pt"),
                                      ("output", "custom/out/different-job")]):
        db.add(JobOutput(job_id=job.id + int(i == 2), kind=kind, path=path, size_bytes=i,
                         drive_file_id=str(i), drive_link=f"https://drive.google.com/file/d/{i}/view"))
    for i in range(1, 104):
        db.add(JobLog(job_id=job.id, sequence=i, stream="stderr" if i % 2 else "stdout", content=f"line {i}"))
    db.commit()
    url = f"/jobs/{job.id}"
    data = client.get(url + "/studio", headers=owner).json()
    assert [(f["path"], f["size_bytes"]) for f in data["files"]] == [
        ("custom/out/results.csv", 0), ("custom/model/a.pt", 1)]
    assert client.get(url + "/logs", headers=host).status_code == 404
    first = client.get(url + "/logs", headers=owner).json()
    assert first["more"] and len(first["chunks"]) == 100
    last = client.get(url + "/logs?after=100", headers=owner).json()
    assert not last["more"] and [c["sequence"] for c in last["chunks"]] == [101, 102, 103]
    assert last["chunks"][-1]["stream"] == "stderr" and last["chunks"][-1]["created_at"]


def test_studio_extension_updates_cost_limit_only_after_success(client, db, run, fund_existing_rental):
    owner, _, rental, job = run
    fund_existing_rental(rental)
    report(db, rental, datetime.utcnow())
    path = f"/rentals/{rental.id}/extend"
    studio = f"/jobs/{job.id}/studio"
    before = client.get(studio, headers=owner).json()["rental"]
    assert client.post(path, headers=owner, json={"hours": 1}).status_code == 402
    assert client.get(studio, headers=owner).json()["rental"] == before
    wallet = db.query(Wallet).filter_by(user_id=rental.renter_id).one()
    wallet.balance = 100
    db.commit()
    assert client.post(path, headers=owner, json={"hours": 1}).status_code == 200
    after = client.get(studio, headers=owner).json()["rental"]
    assert after["hours"] == 3 and after["max_cost"] == 285 and after["ends_at"] > before["ends_at"]
    db.refresh(wallet)
    assert wallet.balance == 5 and wallet.reserved == 190 + 95
