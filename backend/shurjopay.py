"""BDT test payments via shurjoPay's hosted sandbox. No live gateway configuration."""
import re
from decimal import Decimal, InvalidOperation
from secrets import token_hex
from urllib.parse import parse_qs, urlsplit

import requests
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

import config
from billing import begin_write, get_or_create_wallet, record_txn
from models import SandboxPayment

API = "https://sandbox.shurjopayment.com/api"
CHECKOUT_HOST = "sandbox.securepay.shurjopayment.com"
CALLBACK = "/wallet/shurjopay"


def configured():
    try:
        origin = urlsplit(config.FRONTEND_URL)
        local = origin.scheme == "http" and origin.hostname in ("localhost", "127.0.0.1", "::1")
        return bool(config.SHURJOPAY_USERNAME and config.SHURJOPAY_PASSWORD and config.SHURJOPAY_PREFIX
                    and (local or origin.scheme == "https") and origin.hostname and not origin.username
                    and not origin.password and not origin.path and not origin.query and not origin.fragment)
    except ValueError:
        return False


def _post(path, body, token=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        response = requests.post(API + path, json=body, headers=headers,
                                 timeout=(6, 20), allow_redirects=False)
        if response.status_code == 200:
            return response.json()
    except (requests.RequestException, ValueError):
        pass
    # Never send authorization details, checkout URLs or raw provider errors to logs.
    raise HTTPException(502, "Could not reach shurjoPay Sandbox. Try again shortly.")


def _authorize():
    if not configured():
        raise HTTPException(503, "Check your sandbox settings in backend/.env and restart the API.")
    data = _post("/get_token", {"username": config.SHURJOPAY_USERNAME, "password": config.SHURJOPAY_PASSWORD})
    if (not isinstance(data, dict) or str(data.get("sp_code")) not in ("200", "1000")
            or str(data.get("token_type")).lower() != "bearer" or not data.get("store_id")
            or not isinstance(data.get("token"), str) or not data["token"]):
        raise HTTPException(502, "shurjoPay Sandbox authentication failed.")
    return data["token"], str(data["store_id"])


def _matches(data, tran_id, amount):
    try:
        return (data.get("customer_order_id") == tran_id and data.get("currency") == "BDT"
                and Decimal(str(data.get("amount"))) == amount)
    except InvalidOperation:
        return False


def _safe_checkout(url, order_id):
    if not isinstance(url, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", order_id):
        return False
    try:
        parts = urlsplit(url)
        params = parse_qs(parts.query)
        return (parts.scheme == "https" and parts.netloc == CHECKOUT_HOST
                and parts.path.rstrip("/") == "/spaycheckout" and not parts.fragment
                and params.get("order_id") == [order_id] and bool(params.get("token")))
    except ValueError:
        return False


def checkout(db, user_id, amount):
    # The return is a browser navigation. Vite forwards /api/... to FastAPI.
    base = config.FRONTEND_URL + "/api" + CALLBACK
    tran_id = "TG" + token_hex(14)
    db.rollback()  # release the auth read transaction during remote calls
    token, store = _authorize()
    data = _post("/secret-pay", {
        "prefix": config.SHURJOPAY_PREFIX, "token": token, "store_id": store,
        "order_id": tran_id, "amount": f"{amount:.2f}", "currency": "BDT",
        "return_url": base + "/return", "cancel_url": base + "/cancel",
        # This store is shared by sandbox developers. Use synthetic test details only.
        "customer_name": "TensorGrid Sandbox", "customer_email": "sandbox@example.com",
        "customer_address": "Dhaka", "customer_city": "Dhaka", "customer_country": "BD",
        "customer_post_code": "1207", "customer_phone": "01700000000", "client_ip": "127.0.0.1",
    }, token)
    if (not isinstance(data, dict) or not _matches(data, tran_id, amount)
            or data.get("transactionStatus") != "Initiated" or not isinstance(data.get("sp_order_id"), str)
            or not _safe_checkout(data.get("checkout_url"), data["sp_order_id"])):
        raise HTTPException(502, "shurjoPay returned an invalid checkout. No funds were added.")
    db.add(SandboxPayment(tran_id=tran_id, user_id=user_id, amount=amount, sp_order_id=data["sp_order_id"]))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Duplicate payment order. Start a new checkout.")
    return {"tran_id": tran_id, "checkout_url": data["checkout_url"], "sandbox": True,
            "message": "Test payment only. No real money is transferred."}


def _verify(tran_id, order_id, amount):
    # Always obtain a fresh token. A previous token can expire while the user pays.
    token, _ = _authorize()
    result = _post("/verification", {"order_id": order_id}, token)
    if not isinstance(result, list) or len(result) != 1 or not isinstance(result[0], dict):
        raise HTTPException(502, "shurjoPay could not confirm this order. Check payment again later.")
    row = result[0]
    if row.get("order_id") != order_id or not _matches(row, tran_id, amount):
        raise HTTPException(400, "The shurjoPay order or amount does not match. No credit applied.")
    code = str(row.get("sp_code"))
    if code != "1000":
        # The hosted sandbox returns 1061 on cancellation, the REST guide also lists 1002.
        return {"1001": "failed", "1002": "cancelled", "1061": "cancelled"}.get(code, "pending"), None
    gateway_id = str(row.get("id", ""))
    try:
        # The hosted sandbox spells this field "recived_amount". The REST guide
        # uses "received_amount". Accept either spelling, reject conflicting totals.
        received = [row[key] for key in ("recived_amount", "received_amount") if key in row]
        paid = (Decimal(str(row.get("payable_amount"))) == amount and received
                and all(Decimal(str(value)) == amount for value in received))
    except InvalidOperation:
        paid = False
    if (not paid or not re.fullmatch(r"[1-9][0-9]{0,63}", gateway_id)
            or str(row.get("bank_status")).lower() != "success"
            or str(row.get("transaction_status")).lower() != "success"):
        raise HTTPException(400, "Incomplete shurjoPay confirmation. No credit applied.")
    return "verified", gateway_id


def reconcile(db, payment):
    """Only the locally bound order can credit its owner, once across returns and retries."""
    if payment.status == "verified":
        return "verified"
    tran_id, order_id, amount = payment.tran_id, payment.sp_order_id, payment.amount
    db.rollback()
    status, gateway_id = _verify(tran_id, order_id, amount)
    begin_write(db)
    payment = db.get(SandboxPayment, tran_id, with_for_update=True, populate_existing=True)
    if not payment or (payment.sp_order_id, payment.amount) != (order_id, amount):
        raise HTTPException(409, "Payment order changed. Refresh your wallet.")
    if payment.status == "verified":
        return "verified"
    if status != "verified":
        if status != "pending":
            payment.status = status
            db.commit()
        return payment.status
    payment.gateway_id, payment.status = gateway_id, "verified"
    try:
        db.flush()  # unique gateway ID claimed before wallet and ledger writes
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This payment has already been credited.")
    wallet = get_or_create_wallet(db, payment.user_id, lock=True)
    wallet.balance += amount
    record_txn(db, wallet, type="topup", amount=amount, status="verified",
               reference="shurjoPay Sandbox · test payment", gateway_ref=order_id)
    db.commit()
    return "verified"
