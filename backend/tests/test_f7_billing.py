"""Money conservation and hostile lifecycle cases over real API / SQLite transactions."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from decimal import Decimal
from threading import Barrier

import pytest

import node_health
from models import Node, NodeTelemetry, Rental, Transaction, Wallet

REPORT = dict(gpu_util_pct=35, vram_used_gb=1, vram_total_gb=8, gpu_temp_c=42,
              cpu_util_pct=6, ram_used_gb=4, ram_total_gb=16, simulated=False)
INVENTORY = dict(gpu_name="RTX", cpu_model="CPU", cpu_cores=8, work_path="D:\\TensorGrid",
                 free_disk_gb=500, python_versions=["3.11"])


@pytest.fixture
def market(make_user, login, db, client):
    owner = make_user("renter@f7.test", is_host=True)
    host = make_user("host@f7.test", is_host=True)
    wallet = db.query(Wallet).filter_by(user_id=owner).one()
    wallet.balance = 1000
    node = Node(host_id=host, gpu_model="RTX", vram_gb=8, cpu_model="CPU", cpu_cores=8,
                system_ram_gb=16, hourly_rate=100, agent_api_key="f7-agent", python_versions=["3.11"],
                work_path="D:\\TensorGrid", free_disk_gb=200)
    db.add(node)
    db.commit()
    agent = {"X-Agent-Key": "f7-agent"}
    assert client.post("/agent/heartbeat", headers=agent, json={**REPORT, **INVENTORY}).status_code == 200
    return login(owner), login(host), node.id, agent


def rent(client, market, hours=5, **params):
    headers, _, node, _ = market
    response = client.post("/rentals", headers=headers, json=dict(node_id=node, hours=hours, **params))
    assert response.status_code == 201, response.text
    return response.json()["id"]


def usage(db, rid, elapsed, confirmed, *, simulated=False):
    rental = db.get(Rental, rid)
    start = datetime.utcnow() - timedelta(seconds=elapsed)
    rental.started_at = start
    rental.ends_at = start + timedelta(hours=rental.hours)
    db.query(NodeTelemetry).delete()
    db.add(NodeTelemetry(node_id=rental.node_id, reported_at=start + timedelta(seconds=confirmed),
                         **{**REPORT, "simulated": simulated}))
    db.commit()


def totals(client, market, available, held, paid):
    renter, host, _, _ = market
    w = client.get("/wallet", headers=renter).json()
    h = client.get("/wallet", headers=host).json()
    assert (w["balance"], w["reserved"], w["spent_this_month"]) == (available, held, paid)
    assert h["balance"] == h["host_earnings"] == paid
    assert sum(Decimal(str(i)) for i in (available, held, paid)) == 1000


def test_host_approval_is_enforced_and_pricing_stays_locked(client, db, market):
    renter, host, node, _ = market
    url = f"/rentals/host/nodes/{node}/pricing"
    assert client.get(f"/nodes/{node}", headers=renter).json()["auto_accept"] is True
    change = {"auto_accept": False, "hourly_rate": 125}
    assert client.put(url, headers=renter, json=change).status_code == 403
    assert client.put(url, headers=host, json=change).json()["auto_accept"] is False
    assert client.get(f"/nodes/{node}", headers=renter).json()["auto_accept"] is False
    assert client.get("/nodes/mine", headers=host).json()[0]["auto_accept"] is False
    stale = {"node_id": node, "hours": 2, "expected_rate": 125, "expected_auto_accept": True}
    assert client.post("/rentals", headers=renter, json=stale).status_code == 409
    totals(client, market, 1000, 0, 0)
    rid = rent(client, market, hours=2, start_mode="now")
    pending, = client.get("/rentals/host/requests", headers=host).json()
    assert pending["id"] == rid and pending["renter_name"] == "Renter"
    assert pending["status"] == "requested" and pending["locked_rate"] == 125
    totals(client, market, 750, 250, 0)
    assert client.put(url, headers=host, json={"hourly_rate": 150}).json()["auto_accept"] is False
    assert client.post(f"/rentals/{rid}/approve", headers=renter).status_code == 403
    assert client.post(f"/rentals/{rid}/approve", headers=host).json()["status"] == "active"
    usage(db, rid, 1810, 1800)
    active, = client.get("/rentals/host/active", headers=host).json()
    assert active["renter_name"] == "Renter" and active["locked_rate"] == 125
    assert active["estimated_cost"] == 62.5
    totals(client, market, 750, 250, 0)


def test_declined_request_returns_hold_and_auto_accept_can_be_restored(client, market):
    renter, host, node, _ = market
    url = f"/rentals/host/nodes/{node}/pricing"
    assert client.put(url, headers=host, json={"auto_accept": False}).status_code == 200
    rid = rent(client, market, expected_auto_accept=False)
    assert client.post(f"/rentals/{rid}/decline", headers=host).status_code == 200
    totals(client, market, 1000, 0, 0)
    assert client.put(url, headers=host, json={"auto_accept": True}).status_code == 200
    rid = rent(client, market, expected_auto_accept=True)
    assert client.get(f"/rentals/{rid}", headers=renter).json()["status"] == "active"
    totals(client, market, 500, 500, 0)


def test_withdrawal_only_spends_unpaid_host_earnings(client, db, market, make_user, login):
    owner, host, _, _ = market
    researcher = login(make_user("researcher@f7.test"))
    assert client.post("/wallet/withdraw", headers=researcher, json={"amount": 10}).status_code == 403
    assert client.post("/wallet/withdraw", headers=owner, json={"amount": 10}).status_code == 402
    rid = rent(client, market)
    usage(db, rid, 3610, 3600)
    assert client.post(f"/rentals/{rid}/complete", headers=owner).status_code == 200
    result = client.post("/wallet/withdraw", headers=host, json={"amount": 25}).json()
    assert result["host_earnings"] == 100 and result["available_earnings"] == 75
    assert client.post("/wallet/withdraw", headers=host, json={"amount": 76}).status_code == 402
    assert client.get("/wallet", headers=host).json()["balance"] == 75


def test_marketplace_scores_completed_and_interrupted_sessions_once(client, db, market):
    owner, _, node_id, agent = market
    finished = rent(client, market, hours=1)
    usage(db, finished, 3602, 3599)
    node_health.mark_offline(db)
    listing = client.get("/nodes", headers=owner).json()[0]
    assert listing["host_reliability"] == 100 and listing["host_sessions"] == 1
    interrupted = rent(client, market, hours=1)
    usage(db, interrupted, 1900, 1800)
    node_health.mark_offline(db)
    node_health.mark_offline(db)
    client.post("/agent/heartbeat", headers=agent, json={**REPORT, **INVENTORY})
    listing = client.get("/nodes", headers=owner).json()[0]
    assert listing["id"] == node_id and listing["host_sessions"] == 2
    assert listing["host_reliability"] == 50 and listing["interrupted_count"] == 1
    totals(client, market, 850, 0, 150)


def test_five_hour_rental_disconnect_after_three_hours(client, db, market):
    owner, host, node, _ = market
    rid = rent(client, market)
    totals(client, market, 500, 500, 0)
    usage(db, rid, 3 * 3600 + 31, 3 * 3600)
    assert node_health.mark_offline(db) == [node]
    node_health.mark_offline(db)
    rental = client.get(f"/rentals/{rid}", headers=owner).json()
    assert rental["status"] == "interrupted" and rental["used_minutes"] == 180
    assert rental["actual_cost"] == 300
    assert client.post(f"/rentals/{rid}/complete", headers=host).status_code == 409
    assert client.post(f"/rentals/{rid}/cancel", headers=owner).status_code == 409
    totals(client, market, 700, 0, 300)
    rows = client.get("/wallet/transactions", headers=owner).json()
    assert [(t["type"], t["amount"]) for t in rows] == [("refund", 200), ("charge", -300), ("escrow", -500)]
    assert len(client.get("/wallet/transactions", headers=host).json()) == 1
    assert client.get("/wallet/holds", headers=owner).json()["holds"] == []


@pytest.mark.parametrize("action", ["complete", "cancel"])
def test_early_exit_only_full_confirmed_minutes_and_no_client_override(client, db, market, action):
    owner, host, node, _ = market
    client.put(f"/rentals/host/nodes/{node}/pricing", headers=host, json={"hourly_rate": 95})
    rid = rent(client, market)
    usage(db, rid, 125, 119)
    assert client.post(f"/rentals/{rid}/complete", headers=owner, json={"used_minutes": 0}).status_code == 422
    assert client.get("/wallet/holds", headers=owner).json()["holds"][0]["estimate"] == 1.58
    result = client.post(f"/rentals/{rid}/{action}", headers=owner).json()
    assert result["used_minutes"] == 1 and result["actual_cost"] == 1.58
    totals(client, market, 998.42, 0, 1.58)


def test_reconnection_before_watcher_cannot_bill_outage(client, db, market):
    owner, _, node, agent = market
    rid = rent(client, market)
    usage(db, rid, 3 * 3600, 60 * 60)
    assert client.post("/agent/heartbeat", headers=agent, json=REPORT).json()["status"] == "online"
    assert client.get(f"/rentals/{rid}", headers=owner).json()["status"] == "interrupted"
    totals(client, market, 900, 0, 100)


def test_simulated_report_ends_escrow_without_extending_cutoff(client, db, market):
    _, _, _, agent = market
    rid = rent(client, market)
    usage(db, rid, 2 * 3600 + 10, 2 * 3600)
    client.post("/agent/heartbeat", headers=agent, json={**REPORT, "simulated": True})
    totals(client, market, 800, 0, 200)


def test_no_valid_report_means_full_refund_and_no_earning(client, db, market):
    owner, _, _, _ = market
    rid = rent(client, market)
    usage(db, rid, 200, 170, simulated=True)
    client.post(f"/rentals/{rid}/complete", headers=owner)
    totals(client, market, 1000, 0, 0)
    assert db.query(Transaction).filter_by(type="refund").one().amount == 500
    assert db.query(Transaction).filter_by(type="earning").count() == 0


def test_automatic_expiry_uses_booking_boundary_and_never_overruns(client, db, market):
    owner, _, _, _ = market
    rid = rent(client, market, 1)
    usage(db, rid, 3603, 3598)
    node_health.mark_offline(db)
    node_health.mark_offline(db)
    assert client.get(f"/rentals/{rid}", headers=owner).json()["used_minutes"] == 60
    assert client.post(f"/rentals/{rid}/extend", headers=owner, json={"hours": 1}).status_code == 409
    totals(client, market, 900, 0, 100)


def test_extension_is_atomic_locked_retry_safe_and_owner_only(client, market):
    owner, host, node, _ = market
    rid = rent(client, market, 1)
    client.put(f"/rentals/host/nodes/{node}/pricing", headers=host, json={"hourly_rate": 900})
    url = f"/rentals/{rid}/extend"
    request = {"hours": 2, "request_id": "extend_1"}
    assert client.post(url, headers=host, json=request).status_code == 404
    assert client.post(url, headers=owner, json={"hours": 1.5}).status_code == 422
    assert client.post(url, headers=owner, json={"hours": 10}).status_code == 402
    result = client.post(url, headers=owner, json=request).json()
    assert result["locked_rate"] == 100 and result["hours"] == 3 and result["max_cost"] == 300
    assert client.post(url, headers=owner, json=request).status_code == 409
    assert client.post(url, headers=owner, json={"hours": 2, "expected_hours": 1}).status_code == 409
    totals(client, market, 700, 300, 0)
    assert client.post(f"/rentals/{rid}/cancel", headers=owner).status_code == 200
    totals(client, market, 1000, 0, 0)


def test_rental_safety_rejections_leave_no_holds(client, db, market):
    owner, host, node, agent = market
    def post(headers, **kwargs):
        return client.post("/rentals", headers=headers, json={"node_id": node, "hours": 1, **kwargs}).status_code
    assert post(owner, hours=11) == 402
    assert post(host) == 403
    assert post(owner, expected_rate=55) == 409
    assert post(owner, hours=True) == 422
    client.post("/agent/heartbeat", headers=agent, json={**REPORT, "simulated": True})
    assert post(owner) == 409
    node_health.mark_offline(db, datetime.utcnow() + timedelta(minutes=1))
    assert post(owner) == 409
    assert db.query(Rental).count() == db.query(Transaction).count() == 0
    totals(client, market, 1000, 0, 0)


@pytest.mark.parametrize("action", ["cancel", "decline"])
def test_requested_is_never_billed_and_refunded_once(client, market, action):
    owner, host, _, _ = market
    rid = rent(client, market, start_mode="scheduled")
    totals(client, market, 500, 500, 0)
    headers = owner if action == "cancel" else host
    assert client.post(f"/rentals/{rid}/{action}", headers=headers).status_code == 200
    assert client.post(f"/rentals/{rid}/approve", headers=host).status_code == 409
    totals(client, market, 1000, 0, 0)


def test_approval_and_settlement_fail_closed_on_corrupt_hold(client, db, market):
    owner, host, _, _ = market
    rid = rent(client, market, start_mode="scheduled")
    db.query(Wallet).filter(Wallet.reserved > 0).update({"reserved": 1})
    db.commit()
    for action, headers in [("approve", host), ("cancel", owner)]:
        assert client.post(f"/rentals/{rid}/{action}", headers=headers).status_code == 409
    assert db.query(Transaction).count() == 1
    assert db.get(Rental, rid).status == "requested"


def race(*operations):
    barrier = Barrier(len(operations))
    def run(op):
        barrier.wait(timeout=5)
        return op().status_code
    with ThreadPoolExecutor(max_workers=len(operations)) as pool:
        return sorted(pool.map(run, operations))


def test_simultaneous_holds_cannot_spend_same_balance(client, db, market):
    owner, host, node, agent = market
    second = Node(host_id=db.get(Node, node).host_id, gpu_model="GPU", cpu_model="CPU", cpu_cores=4,
                  vram_gb=8, system_ram_gb=16, hourly_rate=100, agent_api_key="second", python_versions=["3.11"],
                  work_path="D:\\TensorGrid", free_disk_gb=200)
    db.add(second)
    db.commit()
    second_id = second.id
    client.post("/agent/heartbeat", headers={"X-Agent-Key": "second"},
                json={**REPORT, **INVENTORY, "gpu_name": "GPU", "cpu_cores": 4})
    def book(n):
        return client.post("/rentals", headers=owner, json={"hours": 7, "node_id": n})
    assert race(lambda: book(node), lambda: book(second_id)) == [201, 402]
    totals(client, market, 300, 700, 0)
    assert db.query(Rental).count() == 1


def test_concurrent_booking_and_settlement_are_single_use(client, db, market):
    owner, host, node, _ = market
    def book():
        return client.post("/rentals", headers=owner, json={"hours": 3, "node_id": node})
    assert race(book, book) == [201, 409]
    rid = db.query(Rental).one().id
    usage(db, rid, 3604, 3600)
    assert race(lambda: client.post(f"/rentals/{rid}/cancel", headers=owner),
                lambda: client.post(f"/rentals/{rid}/complete", headers=host)) == [200, 409]
    totals(client, market, 900, 0, 100)
    assert db.query(Transaction).filter_by(type="earning").count() == 1
    assert db.query(Transaction).filter_by(type="refund").count() == 1


def test_cannot_extend_unfunded_rental(client, db, market):
    owner, _, _, _ = market
    rid = rent(client, market, 1)
    db.get(Rental, rid).escrow_txn_id = None
    db.commit()
    assert client.post(f"/rentals/{rid}/extend", headers=owner, json={"hours": 1}).status_code == 409
    totals(client, market, 900, 100, 0)


def test_admin_reversal_preserves_ledger_and_does_not_refund_twice(client, db, market, login, make_user):
    owner, host, _, _ = market
    admin = login(make_user("admin@f7.test", is_admin=True))
    rid = rent(client, market)
    usage(db, rid, 3601, 3600)
    assert client.post(f"/rentals/{rid}/complete", headers=owner).status_code == 200
    totals(client, market, 900, 0, 100)
    url = f"/rentals/{rid}/refund"
    body = {"reason": "Confirmed billing error"}
    for headers in owner, host:
        assert client.post(url, headers=headers, json=body).status_code == 403
    def refund():
        return client.post(url, headers=admin, json=body)
    assert race(refund, refund) == [200, 409]
    totals(client, market, 1000, 0, 0)
    assert db.query(Transaction).filter_by(type="charge").one().amount == -100
    assert db.query(Transaction).filter_by(status="corrected").one().amount == 100
    assert db.query(Transaction).filter_by(type="reversal").one().amount == -100


def test_approval_cannot_conflict_with_active_session(client, db, market, login, make_user):
    owner, host, node, _ = market
    rid = rent(client, market, start_mode="scheduled")
    uid = make_user("second@f7.test")
    second = login(uid)
    db.query(Wallet).filter_by(user_id=uid).one().balance = 200
    db.commit()
    other = client.post("/rentals", headers=second, json={"node_id": node, "hours": 1}).json()
    path = f"/rentals/{rid}/approve"
    assert client.post(path, headers=host).status_code == 409
    assert client.post(f"/rentals/{other['id']}/complete", headers=second).status_code == 200
    assert client.post(path, headers=host).json()["status"] == "active"
    assert client.post(path, headers=host).status_code == 409
    totals(client, market, 500, 500, 0)
