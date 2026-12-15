"""Exercise the wallet, rental, marketplace and job routers in the merged API."""
from models import Node


def test_researcher_can_launch_a_job_on_a_rented_node(client, db, make_user, login):
    host = login(make_user("host@example.com", is_host=True))
    researcher = login(make_user("researcher@example.com"))
    node = client.post("/nodes", headers=host, json={
        "gpu_model": "RTX 4090", "vram_gb": 24, "cpu_model": "Ryzen 9",
        "cpu_cores": 16, "system_ram_gb": 64, "python_versions": ["3.11"], "hourly_rate": 50,
    })
    assert node.status_code == 201, node.text
    node_id = node.json()["id"]
    db.get(Node, node_id).status = "online"
    db.commit()

    wallet = client.post("/wallet/add-funds", headers=researcher, json={"amount": 100})
    assert wallet.status_code == 200, wallet.text
    rental = client.post("/rentals", headers=researcher, json={"node_id": node_id, "hours": 1})
    assert rental.status_code == 201, rental.text
    assert rental.json()["status"] == "active"

    job = client.post("/jobs", headers=researcher, json={
        "rental_id": rental.json()["id"], "name": "Training run",
        "entry_command": "python train.py", "python_version": "3.11",
    })
    assert job.status_code == 201, job.text
    job_id = job.json()["id"]
    launched = client.post(f"/jobs/{job_id}/launch", headers=researcher)
    assert launched.status_code == 200, launched.text
    assert launched.json()["status"] == "running"
