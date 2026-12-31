"""Exercise the real agent API, listing changes and escrow paths in the isolated test DB."""
import io
import zipfile
from datetime import datetime, timedelta

import pytest

from models import NodeTelemetry, Rental, Transaction, Wallet

LISTING = dict(gpu_model="RTX 4090", vram_gb=24, cpu_model="AMD Ryzen 9 5900X", cpu_cores=12,
               system_ram_gb=64, work_path="D:\\TensorGrid", free_disk_gb=200, python_versions=["3.11"], hourly_rate=95)
REPORT = dict(gpu_name="NVIDIA GeForce RTX 4090", gpu_util_pct=4, vram_used_gb=1, vram_total_gb=23.98,
              gpu_temp_c=46, cpu_model="AMD Ryzen 9 5900X 12-Core Processor", cpu_cores=12, cpu_util_pct=5,
              ram_used_gb=4, ram_total_gb=63.85, work_path="D:\\TensorGrid", free_disk_gb=412.3, python_versions=["3.13", "3.11"],
              simulated=False)


@pytest.fixture
def setup(client, db, make_user, login):
    host = login(make_user("host@inventory.test", is_host=True))
    other = login(make_user("other@inventory.test", is_host=True))
    uid = make_user("renter@inventory.test")
    db.query(Wallet).filter_by(user_id=uid).one().balance = 500
    db.commit()
    renter = login(uid)
    node = client.post("/nodes", headers=host, json=LISTING).json()
    agent = {"X-Agent-Key": node["agent_api_key"]}
    return host, other, renter, agent, node["id"]


def beat(client, agent, **changes):
    result = client.post("/agent/heartbeat", headers=agent, json={**REPORT, **changes})
    assert result.status_code == 200, result.text
    return result.json()


def test_worker_zip_is_host_only_and_contains_just_runtime_files(client, setup):
    host, _, renter, agent, _ = setup
    url = "/nodes/worker-agent.zip"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=renter).status_code == 403
    response = client.get(url, headers=host)
    assert response.headers["content-type"] == "application/zip"
    assert "attachment" in response.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(response.content)) as files:
        assert files.testzip() is None
        assert set(files.namelist()) == {"agent.py", "metrics.py", "hardware.py", "sandbox.py", "execution.py",
                                         "requirements.txt", "guard_boot.py", "recovery.py", "CONNECT.md"}
        assert b"--prompt-key" in files.read("CONNECT.md")
        for name in files.namelist():
            assert agent["X-Agent-Key"].encode() not in files.read(name)


@pytest.mark.parametrize("change,field", [
    ({"gpu_name": "NVIDIA GeForce RTX 4090 Laptop GPU"}, "gpu_model"),
    ({"vram_total_gb": 12}, "vram_gb"),
    ({"cpu_model": "AMD Ryzen 9 5900"}, "cpu_model"),
    ({"cpu_cores": 8}, "cpu_cores"),
    ({"ram_total_gb": 32}, "system_ram_gb"),
    ({"free_disk_gb": 199.9}, "free_disk_gb"),
    ({"work_path": "C:\\Temp"}, "work_path"),
    ({"python_versions": ["3.10", "3.13"]}, "python_versions"),
])
def test_every_mismatch_blocks_booking_without_escrow(client, db, setup, change, field):
    host, _, renter, agent, nid = setup
    result = beat(client, agent, **change)
    assert result["verification_status"] == "mismatch"
    assert result["mismatched_fields"] == [field]
    public = client.get("/nodes", headers=renter).json()[0]
    assert public["verification_status"] == "mismatch" and not public["rental_available"]
    assert "detected" not in public and "agent_api_key" not in public
    assert client.post("/rentals", headers=renter, json={"node_id": nid, "hours": 1}).status_code == 409
    assert db.query(Transaction).count() == db.query(Rental).count() == 0
    assert client.get("/wallet", headers=renter).json()["balance"] == 500


def test_pending_simulated_old_agents_and_private_history(client, setup):
    host, other, renter, agent, nid = setup
    url = f"/nodes/{nid}/verification"
    assert client.get(url, headers=host).json()["status"] == "pending"
    assert client.get(url, headers=renter).status_code == 403
    assert client.get(url, headers=other).status_code == 404
    assert client.post(url, headers=other).status_code == 404
    assert client.post("/agent/heartbeat", headers=host, json=REPORT).status_code == 401
    for changes in ({"simulated": True}, {"gpu_name": "Simulated GPU"}, {"cpu_model": None},
                    {"cpu_model": "Unknown"}, {"python_versions": None}, {"free_disk_gb": None}, {"work_path": None}):
        assert beat(client, agent, **changes)["verification_status"] == "pending"
        assert client.post("/rentals", headers=renter, json={"node_id": nid, "hours": 1}).status_code == 409
    assert beat(client, agent)["verification_status"] == "verified"
    assert beat(client, agent, simulated=True)["verification_status"] == "pending"
    result = client.get(url, headers=host).json()
    assert result["current"]["detected"] is None
    assert result["current"]["reason"] == "simulated"
    assert not client.get(f"/nodes/{nid}", headers=renter).json()["rental_available"]


def test_edit_reverify_and_history_stable_across_reconnect(client, setup, db):
    host, _, renter, agent, nid = setup
    path = f"/nodes/{nid}"
    url = path + "/verification"
    def check():
        return client.get(url, headers=host).json()
    assert beat(client, agent)["verification_status"] == "verified"
    beat(client, agent, cpu_util_pct=99, gpu_temp_c=45, python_versions=["3.11", "3.13"])
    assert len(check()["history"]) == 1
    updated = client.put(path, headers=host, json={"hourly_rate": 88, "auto_accept": False}).json()
    assert updated["rental_available"] and updated["verification_status"] == "verified"
    assert client.post(url, headers=host, json={"verification_status": "verified"}).json()["status"] == "pending"
    assert not client.get(path, headers=renter).json()["rental_available"]
    assert beat(client, agent)["verification_status"] == "verified"
    db.query(NodeTelemetry).update({"reported_at": datetime.utcnow() - timedelta(days=2)})
    db.commit()
    assert not client.get(path, headers=renter).json()["rental_available"]
    assert beat(client, agent, vram_total_gb=12)["verification_status"] == "mismatch"
    changed = client.put(path, headers=host, json={"vram_gb": 12, "verification_status": "verified"}).json()
    assert changed["verification_status"] == "pending" and not changed["rental_available"]
    assert beat(client, agent, vram_total_gb=12)["verification_status"] == "verified"
    events = check()["history"]
    assert [e["reason"] for e in events] == ["report", "edited", "report", "report", "requested", "report"]
    assert events[2]["registered"]["vram_gb"] == 24
    assert events[2]["detected"]["vram_gb"] == 12 and events[2]["mismatched_fields"] == ["vram_gb"]
    assert events[0]["registered"]["vram_gb"] == 12 and all(e["checked_at"] for e in events)
    assert client.get(url + "?limit=2&offset=2", headers=host).json()["history"] == events[2:4]


def test_equivalent_model_names_and_removed_node_key(client, setup):
    host, _, _, agent, nid = setup
    assert beat(client, agent, cpu_model="Ryzen 9 5900X")["verification_status"] == "verified"
    assert client.delete(f"/nodes/{nid}", headers=host).is_success
    assert client.post("/agent/heartbeat", headers=agent, json=REPORT).status_code == 401
    assert client.get(f"/nodes/{nid}/verification", headers=host).status_code == 404


def test_recheck_at_manual_approval_and_preserve_running_session(client, setup, db):
    host, _, renter, agent, nid = setup
    beat(client, agent)
    body = {"node_id": nid, "hours": 2, "start_mode": "scheduled"}
    rid = client.post("/rentals", headers=renter, json=body).json()["id"]
    path = f"/rentals/{rid}"
    result = beat(client, agent, gpu_name="GTX 1050 Ti", vram_total_gb=4, ram_total_gb=8)
    assert set(result["mismatched_fields"]) == {"gpu_model", "vram_gb", "system_ram_gb"}
    assert client.post(path + "/approve", headers=host).status_code == 409
    assert client.get(path, headers=renter).json()["status"] == "requested"
    assert client.get("/wallet", headers=renter).json()["reserved"] == 190
    beat(client, agent)
    assert client.post(path + "/approve", headers=host).json()["status"] == "active"
    client.put(f"/nodes/{nid}", headers=host, json={"cpu_cores": 16})
    assert beat(client, agent)["verification_status"] == "mismatch"
    assert client.get(path, headers=renter).json()["status"] == "active"
    assert db.query(Transaction).count() == 1


# ── training folder and free disk ──
@pytest.mark.parametrize("typed,stored", [
    ("D:\\TensorGrid", "D:\\TensorGrid"), ('"d:/ai jobs/"', "D:\\ai jobs"), ("E:", "E:\\"), ("/srv//tensorgrid/", "/srv/tensorgrid"),
])
def test_training_folder_is_normalized(client, setup, typed, stored):
    host, *_, nid = setup
    result = client.put(f"/nodes/{nid}", headers=host, json={"work_path": typed})
    assert result.status_code == 200 and result.json()["work_path"] == stored


@pytest.mark.parametrize("bad", ["", '""', "tensorgrid", "D:tensorgrid", "D:\\a\\..\\b", "/srv/../etc", "\\\\server\\share",
                                 "D:\\what?", "D:\\" + "x" * 60, "/a\nb", None])
def test_unusable_training_folder_is_rejected(client, setup, bad):
    host, *_, nid = setup
    assert client.put(f"/nodes/{nid}", headers=host, json={"work_path": bad}).status_code == 422
    assert client.post("/nodes", headers=host, json={**LISTING, "work_path": bad}).status_code == 422


def test_training_folder_and_free_disk_are_required_to_host(client, setup):
    host, *_ = setup
    for field in ("work_path", "free_disk_gb"):
        assert client.post("/nodes", headers=host, json={k: v for k, v in LISTING.items() if k != field}).status_code == 422
    assert client.post("/nodes", headers=host, json={**LISTING, "free_disk_gb": 0}).status_code == 422


def test_worker_reads_its_folder_and_only_the_host_sees_it(client, setup):
    host, _, renter, agent, nid = setup
    assert client.get("/agent/config").status_code == 401
    assert client.get("/agent/config", headers=agent).json() == {"node_id": nid, "work_path": "D:\\TensorGrid"}
    client.put(f"/nodes/{nid}", headers=host, json={"work_path": "E:\\jobs"})
    assert beat(client, agent, work_path="E:\\jobs")["work_path"] == "E:\\jobs"
    for public in (client.get(f"/nodes/{nid}", headers=renter), client.get("/nodes", headers=renter)):
        assert "work_path" not in public.text and "jobs" not in public.text
    assert client.get(f"/nodes/{nid}", headers=renter).json()["free_disk_gb"] == 200


def test_unusable_folder_blocks_the_node_and_tells_the_host_why(client, setup):
    host, _, renter, agent, nid = setup
    result = beat(client, agent, work_path_error="Drive D:\\ was not found on this computer", free_disk_gb=None)
    assert result["verification_status"] == "mismatch"
    assert result["mismatched_fields"] == ["work_path", "free_disk_gb"]
    current = client.get(f"/nodes/{nid}/verification", headers=host).json()["current"]
    assert "Drive D:\\ was not found" in current["detected"]["work_path"]
    assert client.post("/rentals", headers=renter, json={"node_id": nid, "hours": 1}).status_code == 409


def test_existing_node_without_a_folder_must_be_completed(client, setup, db):
    from models import NodeTrainingDisk
    host, _, _, agent, nid = setup
    db.query(NodeTrainingDisk).delete()
    db.commit()
    assert client.get("/agent/config", headers=agent).json()["work_path"] is None
    result = beat(client, agent, work_path=None, work_path_error="No training folder is set for this node", free_disk_gb=None)
    assert set(result["mismatched_fields"]) == {"work_path", "free_disk_gb"}
    fixed = client.put(f"/nodes/{nid}", headers=host, json={"work_path": "D:\\TensorGrid", "free_disk_gb": 100}).json()
    assert fixed["verification_status"] == "pending"
    assert beat(client, agent)["verification_status"] == "verified"


def test_changing_free_space_updates_the_reading_without_new_history(client, setup):
    host, _, _, agent, nid = setup
    url = f"/nodes/{nid}/verification"
    for free in (412.3, 380.1, 200):
        assert beat(client, agent, free_disk_gb=free)["verification_status"] == "verified"
    result = client.get(url, headers=host).json()
    assert len(result["history"]) == 1 and result["current"]["detected"]["free_disk_gb"] == 200
    assert beat(client, agent, free_disk_gb=120)["mismatched_fields"] == ["free_disk_gb"]
    assert beat(client, agent, free_disk_gb=0)["verification_status"] == "mismatch"
    assert len(client.get(url, headers=host).json()["history"]) == 2
