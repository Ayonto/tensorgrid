"""Exercise the wallet, rental, marketplace and job routers in the merged API."""
import drive
from models import DriveConnection, Node, Workspace


def test_researcher_can_launch_a_job_on_a_rented_node(client, db, make_user, login, monkeypatch):
    host = login(make_user("host@example.com", is_host=True))
    owner = make_user("researcher@example.com")
    researcher = login(owner)
    db.add(DriveConnection(user_id=owner, refresh_token_enc="unused"))
    db.add(Workspace(user_id=owner, name="Project", drive_folder_id="folder"))
    monkeypatch.setattr(drive.Drive, "walk", lambda self, folder: ([{"path": "train.py", "copyable": True}], False))
    node = client.post("/nodes", headers=host, json={
        "gpu_model": "RTX 4090", "vram_gb": 24, "cpu_model": "Ryzen 9",
        "cpu_cores": 16, "system_ram_gb": 64, "python_versions": ["3.11"], "hourly_rate": 50,
    })
    assert node.status_code == 201, node.text
    node_id = node.json()["id"]
    db.commit()
    agent = {"X-Agent-Key": db.get(Node, node_id).agent_api_key}
    response = client.post("/agent/heartbeat", headers=agent, json={
        "gpu_util_pct": 5, "vram_used_gb": 1, "vram_total_gb": 24, "gpu_temp_c": 45,
        "cpu_util_pct": 6, "ram_used_gb": 4, "ram_total_gb": 64, "simulated": False,
    })
    assert response.status_code == 200

    wallet = client.post("/wallet/add-funds", headers=researcher, json={"amount": 100})
    assert wallet.status_code == 200, wallet.text
    rental = client.post("/rentals", headers=researcher, json={"node_id": node_id, "hours": 1})
    assert rental.status_code == 201, rental.text
    assert rental.json()["status"] == "active"

    job = client.post("/jobs", headers=researcher, json={
        "rental_id": rental.json()["id"], "name": "Training run",
        "entry_command": "python train.py", "python_version": "3.11", "workspace_drive_folder": "folder",
        "as_draft": True,
    })
    assert job.status_code == 201, job.text
    job_id = job.json()["id"]
    launched = client.post(f"/jobs/{job_id}/launch", headers=researcher)
    assert launched.status_code == 200, launched.text
    assert launched.json()["status"] == "queued" and launched.json()["started_at"] is None
    assert client.get("/agent/jobs/next?protocol=2", headers=agent).json()["job"]["id"] == job_id
    assert client.get(f"/jobs/{job_id}", headers=researcher).json()["status"] == "running"
