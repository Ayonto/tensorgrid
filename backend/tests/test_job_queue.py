"""Exercise the queue through the researcher and worker APIs, with real rental escrow."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier

import pytest

import drive
import node_health
from job_execution import expire_jobs
from models import DriveConnection, Job, JobRun, Node, QueueEntry, Rental, RentalNotice, Wallet, Workspace

NEXT = "/agent/jobs/next?protocol=2"


@pytest.fixture
def queue(client, db, make_user, login, monkeypatch):
    owner = make_user("researcher@queue.test")
    user = login(owner)
    host = login(make_user("host@queue.test", is_host=True))
    db.query(Wallet).filter_by(user_id=owner).one().balance = 1000
    db.add(DriveConnection(user_id=owner, refresh_token_enc="unused"))
    db.add(Workspace(user_id=owner, name="Project", drive_folder_id="project"))
    db.commit()
    monkeypatch.setattr(drive.Drive, "walk", lambda *_: ([{"path": "train.py", "copyable": True}], False))

    def book():
        specs = dict(gpu_model="RTX 3060", vram_gb=12, cpu_model="CPU", cpu_cores=6,
                     system_ram_gb=16, python_versions=["3.11"], hourly_rate=60,
                     work_path="D:\\TensorGrid", free_disk_gb=200)
        node = client.post("/nodes", headers=host, json=specs).json()
        agent = {"X-Agent-Key": node["agent_api_key"]}
        report = dict(gpu_name="RTX 3060", vram_total_gb=12, vram_used_gb=1, gpu_util_pct=10,
                      gpu_temp_c=50, cpu_model="CPU", cpu_cores=6, cpu_util_pct=1, ram_total_gb=16,
                      ram_used_gb=5, work_path="D:\\TensorGrid", free_disk_gb=500, python_versions=["3.11"], simulated=False)
        assert client.post("/agent/heartbeat", headers=agent, json=report).json()["verification_status"] == "verified"
        rental = client.post("/rentals", headers=user, json={"node_id": node["id"], "hours": 1}).json()
        return rental["id"], agent

    rid, agent = book()

    def submit(name, rental=rid, draft=False):
        spec = dict(name=name, workspace_drive_folder="project", entry_command="python train.py",
                    python_version="3.11", rental_id=rental, as_draft=draft)
        response = client.post("/jobs", headers=user, json=spec)
        assert response.status_code == 201, response.text
        return response.json()["id"]

    return user, host, agent, rid, f"/jobs/queues/{rid}", submit, book


def claim(client, agent):
    return client.get(NEXT, headers=agent).json()["job"]


def finish(client, agent, jid, status="completed"):
    response = client.post(f"/agent/jobs/{jid}/finish", headers=agent,
                           json={"status": status, "exit_code": 0 if status == "completed" else 1})
    assert response.json()["status"] == status, response.text


def test_draft_joins_at_launch_and_legacy_jobs_keep_fifo_order(client, queue, db):
    user, _, agent, _, path, submit, _ = queue
    draft = submit("Late launch", draft=True)
    first, second = submit("One"), submit("Two")
    db.query(QueueEntry).filter_by(job_id=first).delete()  # Existing job from before the queue upgrade.
    db.get(Job, draft).created_at -= timedelta(days=1)
    db.commit()
    assert client.post(f"/jobs/{draft}/launch", headers=user).status_code == 200
    jobs = client.get(path, headers=user).json()["pending"]
    assert [j["id"] for j in jobs] == [first, second, draft]
    assert [j["position"] for j in jobs] == [1, 2, 3]
    assert all(j["status"] == "queued" and j["submitted_at"] and j["name"] for j in jobs)
    order = {"expected_order": [first, second, draft], "job_ids": [draft, first, second]}
    assert client.put(path + "/order", headers=user, json=order).is_success
    last = submit("Added after reorder")
    for jid in [draft, first, second, last]:
        assert claim(client, agent)["id"] == jid and claim(client, agent) is None
        finish(client, agent, jid)
    assert not client.get(path, headers=user).json()["pending"]


def test_pausing_during_training_removal_and_stale_writes(client, queue, db):
    user, _, agent, _, path, submit, _ = queue
    a, b, c = submit("First"), submit("Second"), submit("Third")
    assert claim(client, agent)["id"] == a
    data = client.patch(path, headers=user, json={"paused": True}).json()
    assert data["running"]["id"] == a and data["paused"]
    assert client.delete(f"{path}/jobs/{a}", headers=user).status_code == 409
    assert not db.get(JobRun, a).stop_requested
    assert client.put(path + "/order", headers=user, json={
        "expected_order": [a, b, c], "job_ids": [c, b, a]}).status_code == 409
    assert client.delete(f"{path}/jobs/{b}", headers=user).json()["pending"][0]["position"] == 1
    assert db.get(Job, b).status == "stopped"
    finish(client, agent, a)
    assert claim(client, agent) is None
    assert client.patch(path, headers=user, json={"paused": False}).is_success
    assert claim(client, agent)["id"] == c


def test_rental_and_owner_isolation_and_exact_permutations(client, queue):
    user, other, agent, _, path, submit, book = queue
    a, b = submit("First"), submit("Second")
    rid2, agent2 = book()
    c = submit("Separate", rental=rid2)
    assert client.get(path).status_code == 401
    assert client.get(path, headers=other).status_code == 404
    assert client.patch(path, headers=other, json={"paused": True}).status_code == 404
    assert client.delete(f"{path}/jobs/{a}", headers=other).status_code == 404
    assert client.delete(f"{path}/jobs/{c}", headers=user).status_code == 409
    for order in ([a, a], [b], [a, b, c], [c, b]):
        assert client.put(path + "/order", headers=user, json={"expected_order": [a, b], "job_ids": order}).status_code == 422
    assert client.patch(path, headers=user, json={"paused": True}).is_success
    assert claim(client, agent) is None and claim(client, agent2)["id"] == c


@pytest.mark.parametrize("policy", [True, False])
def test_failure_policy_precedes_next_claim_and_repeated_finish_is_safe(client, queue, policy):
    user, _, agent, _, path, submit, _ = queue
    first, second = submit("Fails"), submit("Next")
    assert client.patch(path, headers=user, json={"pause_on_failure": policy}).is_success
    assert claim(client, agent)["id"] == first
    finish(client, agent, first, "failed")
    state = client.get(path, headers=user).json()
    assert state["paused"] is policy
    if policy:
        assert state["paused_by_job_id"] == first and claim(client, agent) is None
        client.patch(path, headers=user, json={"paused": False})
        finish(client, agent, first, "failed")
    assert claim(client, agent)["id"] == second


def test_preparation_failure_pauses_before_another_claim(client, db, queue):
    user, _, agent, rid, path, submit, _ = queue
    jid = submit("Incompatible")
    submit("Next")
    client.patch(path, headers=user, json={"pause_on_failure": True})
    db.get(Node, db.get(Rental, rid).node_id).python_versions = ["3.12"]
    db.commit()
    assert claim(client, agent) is None and claim(client, agent) is None
    assert client.get(path, headers=user).json()["paused_by_job_id"] == jid


def test_start_limit_waits_for_an_extension(client, queue):
    user, _, agent, rid, path, submit, _ = queue
    job = submit("Needs time")
    for invalid in ({}, {"paused": None}, {"paused": "false"}, {"min_remaining_minutes": -1}, {"role": "host"}):
        assert client.patch(path, headers=user, json=invalid).status_code == 422
    assert client.patch(path, headers=user, json={"min_remaining_minutes": 60}).is_success
    assert claim(client, agent) is None
    assert client.post(f"/rentals/{rid}/extend", headers=user, json={"hours": 1}).is_success
    assert claim(client, agent)["id"] == job


@pytest.mark.parametrize("settle_first", [True, False])
def test_expired_queue_closes_once_and_notifies_only_researcher(client, db, queue, settle_first):
    user, host, agent, rid, path, submit, _ = queue
    jobs = [submit("Waiting A"), submit("Waiting B")]
    client.patch(path, headers=user, json={"paused": True})
    db.get(Rental, rid).ends_at = datetime.utcnow() - timedelta(seconds=1)
    db.commit()
    assert claim(client, agent) is None
    assert client.patch(path, headers=user, json={"paused": False}).status_code == 409
    if settle_first:
        node_health.mark_offline(db)
    expire_jobs(db, datetime.utcnow())
    node_health.mark_offline(db)
    expire_jobs(db, datetime.utcnow())
    state = client.get(path, headers=user).json()
    assert not state["active"] and not state["pending"]
    assert [j["id"] for j in state["unstarted"]] == jobs
    assert all(j["status"] == "interrupted" and not j["started_at"] for j in state["unstarted"])
    assert db.query(RentalNotice).filter_by(event="queue_ended").count() == 1
    def notices(who):
        return [n for n in client.get("/rentals/notices", headers=who).json() if n["event"] == "queue_ended"]
    notice, = notices(user)
    assert notice["unstarted_count"] == 2 and not notices(host)
    assert client.post(f"/rentals/notices/{notice['id']}/read", headers=user).is_success
    assert notices(user)[0]["read"]


def test_reorder_and_claim_serialize(client, queue):
    user, _, agent, _, path, submit, _ = queue
    first, second = submit("One"), submit("Two")
    ready = Barrier(2)
    def order():
        ready.wait(timeout=5)
        return client.put(path + "/order", headers=user, json={
            "expected_order": [first, second], "job_ids": [second, first]}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = pool.submit(order)
        ready.wait(timeout=5)
        claimed = claim(client, agent)["id"]
    assert (result.result(), claimed) in [(200, second), (409, first)]
    assert len(client.get(path, headers=user).json()["pending"]) == 1
