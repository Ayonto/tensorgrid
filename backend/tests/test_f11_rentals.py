"""Fixed-price booking terms, availability, and two-sided confirmations."""
from datetime import datetime, timedelta

import pytest

from models import NodeTelemetry, Rental, RentalNotice, Transaction, Wallet

NODE = dict(gpu_model="RTX 4090", vram_gb=24, cpu_model="Ryzen", cpu_cores=8,
            system_ram_gb=32, python_versions=["3.11"], hourly_rate=95.25,
            work_path="D:\\TensorGrid", free_disk_gb=200)
REPORT = dict(gpu_util_pct=5, vram_used_gb=2, vram_total_gb=24, gpu_temp_c=40,
              cpu_util_pct=8, ram_used_gb=4, ram_total_gb=32, simulated=False,
              gpu_name="RTX 4090", cpu_model="Ryzen", cpu_cores=8,
              work_path="D:\\TensorGrid", free_disk_gb=512, python_versions=["3.11"])


@pytest.fixture
def listing(client, db, make_user, login):
    host = login(make_user("host@f11.test", is_host=True))
    uid = make_user("renter@f11.test")
    renter = login(uid)
    db.query(Wallet).filter_by(user_id=uid).one().balance = 500
    db.commit()
    node = client.post("/nodes", headers=host, json=NODE).json()
    agent = {"X-Agent-Key": node["agent_api_key"]}
    assert client.post("/agent/heartbeat", headers=agent, json=REPORT).status_code == 200
    return host, renter, node["id"], agent


def inbox(client, headers):
    response = client.get("/rentals/notices", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_independent_node_terms_and_price_changes(client, listing):
    host, renter, node, _ = listing
    second = client.post("/nodes", headers=host, json={**NODE, "auto_accept": False, "hourly_rate": 70}).json()
    assert not second["auto_accept"]
    assert client.put(f"/nodes/{node}", headers=host, json={"hourly_rate": 85, "auto_accept": False}).status_code == 200
    mine = client.get("/nodes/mine?include_keys=false", headers=host).json()
    assert {n["id"]: n["hourly_rate"] for n in mine} == {node: 85, second["id"]: 70}
    assert not any(n["agent_api_key"] for n in mine)
    booking = {"node_id": node, "hours": 2, "expected_rate": 85, "expected_auto_accept": False}
    request = client.post("/rentals", headers=renter, json=booking).json()
    assert request["status"] == "requested" and request["max_cost"] == 170
    assert client.put(f"/rentals/host/nodes/{node}/pricing", headers=host,
                      json={"hourly_rate": 110, "auto_accept": True}).status_code == 200
    assert client.get(f"/nodes/{second['id']}", headers=renter).json()["auto_accept"] is False
    pending, = client.get("/rentals/host/requests", headers=host).json()
    assert pending["locked_rate"] == 85 and pending["status"] == "requested"
    url = f"/rentals/{request['id']}"
    assert client.post(url + "/approve", headers=host).json()["locked_rate"] == 85
    assert client.post(url + "/complete", headers=renter).status_code == 200
    assert client.post("/rentals", headers=renter, json=booking).status_code == 409
    new = client.post("/rentals", headers=renter, json={"node_id": node, "hours": 2}).json()
    assert (new["status"], new["locked_rate"], new["max_cost"]) == ("active", 110, 220)
    past, = client.get("/rentals?status=completed", headers=renter).json()
    assert past["locked_rate"] == 85


@pytest.mark.parametrize("manual", [False, True])
def test_confirmation_for_both_parties_is_private_and_keeps_original_terms(
        client, db, listing, manual, login, make_user):
    host, renter, node, _ = listing
    stranger = login(make_user("other@f11.test", is_host=True))
    if manual:
        client.put(f"/rentals/host/nodes/{node}/pricing", headers=host, json={"auto_accept": False})
    booked = client.post("/rentals", headers=renter, json={"node_id": node, "hours": 3}).json()
    url = f"/rentals/{booked['id']}"
    if manual:
        assert inbox(client, host)[0]["event"] == inbox(client, renter)[0]["event"] == "requested"
        assert client.post(url + "/approve", headers=stranger).status_code == 403
        assert client.post(url + "/approve", headers=host).status_code == 200
    assert client.post(url + "/approve", headers=host).status_code == 409
    assert db.query(Transaction).filter_by(type="escrow").count() == 1
    assert client.get("/wallet", headers=renter).json()["reserved"] == 285.75
    assert client.post(url + "/extend", headers=renter, json={"hours": 1}).status_code == 200
    assert client.put(f"/nodes/{node}", headers=host, json={"hourly_rate": 100}).status_code == 200
    assert client.get(url, headers=renter).json()["max_cost"] == 381
    assert inbox(client, stranger) == []
    for participant in (host, renter):
        item, = inbox(client, participant)
        assert item["event"] == "confirmed" and item["rental_id"] == booked["id"]
        assert item["for_host"] is (participant == host)
        assert (item["locked_rate"], item["hours"], item["amount"]) == (95.25, 3, 285.75)
        assert not item["read"]
    read = f"/rentals/notices/{item['id']}/read"
    assert client.post(read, headers=stranger).status_code == 404
    assert client.post(read, headers=host).status_code == 404
    assert client.post(read, headers=renter).status_code == 200
    assert client.post(read, headers=renter).status_code == 200
    assert inbox(client, renter)[0]["read"] and not inbox(client, host)[0]["read"]
    assert client.post(url + "/complete", headers=renter).status_code == 200
    assert inbox(client, host)[0]["event"] == "confirmed"


@pytest.mark.parametrize("action,event", [("cancel", "cancelled"), ("decline", "declined")])
def test_cancelled_requests_replace_pending_notices_and_refund(client, listing, action, event):
    host, renter, node, _ = listing
    body = {"node_id": node, "hours": 1, "start_mode": "scheduled"}
    rid = client.post("/rentals", headers=renter, json=body).json()["id"]
    actor = renter if action == "cancel" else host
    assert client.post(f"/rentals/{rid}/{action}", headers=actor).status_code == 200
    for participant in (host, renter):
        notice, = inbox(client, participant)
        assert notice["event"] == event and notice["amount"] == 95.25
    assert client.get("/wallet", headers=renter).json()["balance"] == 500


def test_invalid_or_unavailable_booking_creates_no_escrow_or_confirmation(client, db, listing):
    host, renter, node, agent = listing
    for hours in [0, -1, 1.5, True, "2"]:
        assert client.post("/rentals", headers=renter, json={"node_id": node, "hours": hours}).status_code == 422
    assert client.post("/rentals", headers=renter, json={"node_id": node, "hours": 6}).status_code == 402
    assert client.get(f"/nodes/{node}", headers=renter).json()["rental_available"]
    db.query(NodeTelemetry).update({"reported_at": datetime.utcnow() - timedelta(hours=1)})
    db.commit()
    assert not client.get("/nodes", headers=renter).json()[0]["rental_available"]
    assert client.post("/agent/heartbeat", headers=agent, json={**REPORT, "simulated": True}).status_code == 200
    assert not client.get("/nodes/mine", headers=host).json()[0]["rental_available"]
    assert client.post("/rentals", headers=renter, json={"node_id": node, "hours": 1}).status_code == 409
    assert db.query(Rental).count() == db.query(Transaction).count() == db.query(RentalNotice).count() == 0
    assert client.get("/wallet", headers=renter).json()["balance"] == 500
