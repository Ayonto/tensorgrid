"""Exercise the wallet, rental, marketplace and job routers in the merged API."""
import pytest

import drive
from models import DriveConnection, Node, Wallet, Workspace


@pytest.mark.parametrize("auto_accept", [True, False])
def test_researcher_can_launch_a_job_on_a_rented_node(client, db, make_user, login, monkeypatch, auto_accept):
    host = login(make_user("host@example.com", is_host=True))
    owner = make_user("researcher@example.com")
    researcher = login(owner)
    db.add(DriveConnection(user_id=owner, refresh_token_enc="unused"))
    db.add(Workspace(user_id=owner, name="Project", drive_folder_id="folder"))
    monkeypatch.setattr(drive.Drive, "walk", lambda self, folder: ([{"path": "train.py", "copyable": True}], False))
    node = client.post("/nodes", headers=host, json={
        "gpu_model": "RTX 4090", "vram_gb": 24, "cpu_model": "Ryzen 9",
        "cpu_cores": 16, "system_ram_gb": 64, "python_versions": ["3.11"], "hourly_rate": 50,
        "work_path": "D:\\TensorGrid", "free_disk_gb": 200,
        "auto_accept": auto_accept,
    })
    assert node.status_code == 201, node.text
    node_id = node.json()["id"]
    db.commit()
    agent = {"X-Agent-Key": db.get(Node, node_id).agent_api_key}
    response = client.post("/agent/heartbeat", headers=agent, json={
        "gpu_util_pct": 5, "vram_used_gb": 1, "vram_total_gb": 24, "gpu_temp_c": 45,
        "cpu_util_pct": 6, "ram_used_gb": 4, "ram_total_gb": 64, "simulated": False,
        "gpu_name": "RTX 4090", "cpu_model": "Ryzen 9", "cpu_cores": 16,
        "work_path": "D:\\TensorGrid", "free_disk_gb": 500, "python_versions": ["3.11"],
    })
    assert response.status_code == 200

    # Funding is covered by F7's sandbox contract tests. This run uses a seeded balance.
    db.query(Wallet).filter_by(user_id=owner).one().balance = 100
    db.commit()
    wallet = client.get("/wallet", headers=researcher)
    assert wallet.status_code == 200, wallet.text
    rental = client.post("/rentals", headers=researcher, json={"node_id": node_id, "hours": 1})
    assert rental.status_code == 201, rental.text
    spec = {
        "rental_id": rental.json()["id"], "name": "Training run",
        "entry_command": "python train.py", "python_version": "3.11", "workspace_drive_folder": "folder",
        "as_draft": True,
    }
    if not auto_accept:
        assert rental.json()["status"] == "requested"
        assert client.get("/jobs/rentals", headers=researcher).json()["rentals"] == []
        assert client.post("/jobs", headers=researcher, json=spec).status_code == 409
        rental = client.post(f"/rentals/{spec['rental_id']}/approve", headers=host)
    assert rental.json()["status"] == "active"
    assert client.get("/jobs/rentals", headers=researcher).json()["rentals"][0]["id"] == spec["rental_id"]
    job = client.post("/jobs", headers=researcher, json=spec)
    assert job.status_code == 201, job.text
    job_id = job.json()["id"]
    launched = client.post(f"/jobs/{job_id}/launch", headers=researcher)
    assert launched.status_code == 200, launched.text
    assert launched.json()["status"] == "queued" and launched.json()["started_at"] is None
    assert client.get("/agent/jobs/next?protocol=2", headers=agent).json()["job"]["id"] == job_id
    assert client.get(f"/jobs/{job_id}", headers=researcher).json()["status"] == "running"
