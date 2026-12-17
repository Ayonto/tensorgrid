"""shurjoPay contract tests. Only test doubles may access the network boundary."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

import pytest
import requests

import config
import shurjopay
from models import SandboxPayment, Transaction, Wallet

RETURN = "/wallet/shurjopay/return"
CANCEL = "/wallet/shurjopay/cancel"
ORDER = "NOKtest01"
HOSTED = "https://sandbox.securepay.shurjopayment.com/spaycheckout/?token=checkout&order_id="


class Response:
    status_code = 200

    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


@pytest.fixture(autouse=True)
def sandbox(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Unexpected outbound sandbox request")
    monkeypatch.setattr(requests.sessions.Session, "request", unexpected)
    monkeypatch.setattr(config, "SHURJOPAY_USERNAME", "test_user")
    monkeypatch.setattr(config, "SHURJOPAY_PASSWORD", "private_password")
    monkeypatch.setattr(config, "SHURJOPAY_PREFIX", "NOK")
    monkeypatch.setattr(config, "FRONTEND_URL", "http://localhost:5173")


@pytest.fixture
def gateway(monkeypatch):
    # Fields and decimal styles observed in the hosted sandbox's verification response.
    data = dict(id=1234, order_id=ORDER, sp_code="1000", currency="BDT", amount="125.2500",
                payable_amount="125.2500", recived_amount="125.2500", bank_status="Success",
                transaction_status="Success")
    state = {"data": data, "sessions": 0, "checkout": {}, "verified": 0}

    def post(url, json, headers, timeout, allow_redirects):
        assert url.startswith("https://sandbox.shurjopayment.com/api/") and not allow_redirects
        assert headers["Accept"] == "application/json" and timeout
        if url.endswith("/get_token"):
            assert json == {"username": "test_user", "password": "private_password"}
            state["sessions"] += 1
            return Response(dict(token="session" + str(state["sessions"]), token_type="Bearer",
                                 store_id=1, sp_code="200", execute_url="https://untrusted.invalid"))
        if url.endswith("/secret-pay"):
            assert headers["Authorization"] == "Bearer " + json["token"]
            assert json["currency"] == "BDT" and json["amount"] == "125.25"
            assert json["store_id"] == "1" and json["prefix"] == "NOK"
            assert json["return_url"] == "http://localhost:5173/api" + RETURN
            assert json["cancel_url"] == "http://localhost:5173/api" + CANCEL
            assert json["customer_email"] == "sandbox@example.com"
            data["customer_order_id"] = json["order_id"]
            response = dict(transactionStatus="Initiated", amount="125.25", currency="BDT",
                            checkout_url=HOSTED + data["order_id"], sp_order_id=data["order_id"],
                            customer_order_id=json["order_id"])
            return Response({**response, **state["checkout"]})
        assert url.endswith("/verification") and "Authorization" in headers
        assert json["order_id"] == state.get("expected_id", ORDER)
        state["verified"] += 1
        return Response(state.get("response", [data]))

    monkeypatch.setattr(requests, "post", post)
    return state


@pytest.fixture
def payment(client, db, login, make_user, gateway):
    owner = login(make_user("both@wallet.test", is_host=True))
    response = client.post("/wallet/add-funds", headers=owner, json={"amount": "125.25"})
    assert response.status_code == 200 and response.json()["sandbox"]
    assert "private_password" not in response.text and "session1" not in response.text
    assert response.json()["checkout_url"] == HOSTED + ORDER
    assert db.query(Transaction).count() == 0 and db.query(Wallet).one().balance == 0
    assert db.query(SandboxPayment).one().status == "pending"
    return owner, "/wallet/payments/" + response.json()["tran_id"] + "/check"


def test_input_access_and_configuration(client, make_user, login, db, monkeypatch):
    headers = login(make_user("researcher@wallet.test"))
    assert client.post("/wallet/add-funds", json={"amount": 10}).status_code == 401
    for amount in [0, -50, 9.99, 500000.01, "12.001", "NaN"]:
        assert client.post("/wallet/add-funds", headers=headers, json={"amount": amount}).status_code == 422
    monkeypatch.setattr(config, "SHURJOPAY_PASSWORD", "")
    assert client.post("/wallet/add-funds", headers=headers, json={"amount": 10}).status_code == 503
    assert not client.get("/wallet", headers=headers).json()["sandbox_configured"]
    assert db.query(SandboxPayment).count() == db.query(Transaction).count() == 0


def test_browser_return_credits_once_and_redirects_to_wallet(client, db, payment, gateway):
    owner, path = payment
    response = client.get(RETURN, params={"order_id": ORDER}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("http://localhost:5173/wallet?checkout=verified&payment=TG")
    assert gateway["sessions"] == 2
    for route in (RETURN, CANCEL):
        client.get(route, params={"order_id": ORDER}, follow_redirects=False)
    assert client.post(path, headers=owner).json() == {"status": "verified"}
    assert gateway["verified"] == 1
    ledger = client.get("/wallet/transactions", headers=owner).json()
    assert len(ledger) == 1 and ledger[0]["status"] == "verified"
    assert ledger[0]["gateway_ref"] == ORDER and ledger[0]["balance_after"] == 125.25
    assert db.query(Wallet).one().balance == Decimal("125.25")


@pytest.mark.parametrize("code,expected", [
    ("1068", "pending"), ("1001", "failed"), ("1002", "cancelled"), (1061, "cancelled"),
    ("unknown", "pending"),
])
def test_browser_cannot_fake_success(client, db, payment, gateway, code, expected):
    gateway["data"].update(sp_code=code)
    response = client.get(RETURN, params={"order_id": ORDER, "sp_code": "1000", "amount": 9999},
                          follow_redirects=False)
    assert response.status_code == 303
    assert db.query(SandboxPayment).one().status == expected
    assert db.query(Transaction).count() == 0 and db.query(Wallet).one().balance == 0


@pytest.mark.parametrize("change", [
    {"amount": "0.01"}, {"amount": "NaN"}, {"amount": "bad"}, {"currency": "USD"},
    {"order_id": "someone-else"}, {"customer_order_id": "wrong-order"},
    {"bank_status": "Failed"}, {"transaction_status": "Canceled"},
    {"payable_amount": "9.99"}, {"recived_amount": None}, {"received_amount": "5.50"},
    {"id": None},
])
def test_inconsistent_paid_receipts_fail_closed(client, db, payment, gateway, change):
    owner, path = payment
    gateway["data"].update(change)
    assert client.post(path, headers=owner).status_code == 400
    assert db.query(SandboxPayment).one().status == "pending"
    assert db.query(Transaction).count() == 0 and db.query(Wallet).one().balance == 0


@pytest.mark.parametrize("change", [
    {"checkout_url": "https://sandbox.securepay.shurjopayment.com.example.org/spaycheckout/"},
    {"checkout_url": HOSTED + "foreign-order"}, {"customer_order_id": "someone-else"},
    {"currency": "USD"}, {"amount": "0.5"}, {"transactionStatus": "Failed"},
])
def test_no_redirect_to_invalid_checkout(client, gateway, make_user, login, db, change):
    owner = login(make_user("buyer@test.com"))
    gateway["checkout"].update(change)
    response = client.post("/wallet/add-funds", headers=owner, json={"amount": "125.25"})
    assert response.status_code == 502 and "private_password" not in response.text
    assert db.query(SandboxPayment).count() == db.query(Transaction).count() == 0


def test_recovery_private_unknown_orders_ignored_and_ambiguous_results_rejected(
        client, db, payment, gateway, login, make_user):
    owner, path = payment
    other = login(make_user("other@wallet.test"))
    assert client.get("/wallet/payments", headers=other).json() == []
    assert client.post(path, headers=other).status_code == 404
    assert client.post(path).status_code == 401
    client.get(RETURN + "?order_id=unknown", follow_redirects=False)
    assert not gateway["verified"]
    for invalid in [[], [gateway["data"], gateway["data"]], {"sp_code": 1000}]:
        gateway["response"] = invalid
        assert client.post(path, headers=owner).status_code == 502
    assert db.query(Transaction).count() == 0
    del gateway["response"]
    gateway["data"]["received_amount"] = gateway["data"].pop("recived_amount")
    assert client.post(path, headers=owner).json()["status"] == "verified"
    assert client.get("/wallet", headers=owner).json()["balance"] == 125.25
    assert client.get("/wallet", headers=other).json()["balance"] == 0


def test_concurrent_return_and_manual_recovery(client, db, payment, monkeypatch):
    owner, path = payment
    barrier = Barrier(2)
    verify = shurjopay._verify

    def concurrent(*args):
        result = verify(*args)
        barrier.wait(timeout=5)
        return result

    monkeypatch.setattr(shurjopay, "_verify", concurrent)
    with ThreadPoolExecutor(max_workers=2) as pool:
        auto = pool.submit(client.get, RETURN + "?order_id=" + ORDER, follow_redirects=False)
        manual = pool.submit(client.post, path, headers=owner)
        assert auto.result().status_code == 303 and manual.result().json()["status"] == "verified"
    assert db.query(Transaction).count() == 1
    assert db.query(Wallet).one().balance == Decimal("125.25")


def test_reused_order_and_verification_ids_are_rejected(client, db, payment, gateway):
    owner, path = payment
    assert client.post(path, headers=owner).json()["status"] == "verified"
    assert client.post("/wallet/add-funds", headers=owner, json={"amount": "125.25"}).status_code == 409
    gateway["expected_id"] = gateway["data"]["order_id"] = "NOKnew"
    second = client.post("/wallet/add-funds", headers=owner, json={"amount": "125.25"}).json()
    assert client.post("/wallet/payments/" + second["tran_id"] + "/check", headers=owner).status_code == 409
    assert db.query(Transaction).count() == 1


def test_timeout_preserves_pending_order_and_hides_credentials(client, payment, db, monkeypatch):
    owner, path = payment

    def timeout(*args, **kwargs):
        raise requests.Timeout("private_password")

    monkeypatch.setattr(requests, "post", timeout)
    response = client.post(path, headers=owner)
    assert response.status_code == 502 and "private_password" not in response.text
    assert db.query(SandboxPayment).one().status == "pending"
    assert db.query(Transaction).count() == 0
