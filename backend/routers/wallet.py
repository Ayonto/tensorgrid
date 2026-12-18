"""F7 · Shared BDT wallet and verified shurjoPay sandbox funding."""
from datetime import datetime
from typing import Literal
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

import config
import shurjopay
from database import get_db
from deps import get_current_user, require_host
from models import Node, Rental, SandboxPayment, Transaction, User, Wallet
from billing import begin_write, claim_request, compute_cost, get_or_create_wallet, last_valid, record_txn
from schemas import AddFunds, TransactionOut, WalletOut, Withdraw

router = APIRouter(prefix="/wallet", tags=["F7 · Wallet & Billing"])


def _earnings(db: Session, wallet: Wallet):
    totals = dict(db.query(Transaction.type, func.sum(Transaction.amount)).filter(
        Transaction.wallet_id == wallet.id,
        Transaction.type.in_(("earning", "reversal", "payout")),
    ).group_by(Transaction.type).all())
    earned = totals.get("earning", 0) + totals.get("reversal", 0)
    available = max(0, min(wallet.balance, earned + totals.get("payout", 0)))
    return earned, available


def _wallet_out(db: Session, wallet: Wallet) -> dict:
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    reversed_ids = db.query(Transaction.rental_id).filter_by(wallet_id=wallet.id, type="refund", status="corrected")
    spent = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.wallet_id == wallet.id,
        Transaction.type == "charge",
        Transaction.rental_id.notin_(reversed_ids),
        Transaction.created_at >= month_start,
    ).scalar()
    earned, available = _earnings(db, wallet)
    return {
        "user_id": wallet.user_id,
        "balance": float(wallet.balance),
        "reserved": float(wallet.reserved),
        "currency": wallet.currency,
        "sandbox_configured": shurjopay.configured(),
        "spent_this_month": abs(float(spent or 0)),
        "host_earnings": float(earned),
        "available_earnings": float(available),
    }


@router.get("", response_model=WalletOut, summary="Wallet overview")
def get_wallet(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    wallet = get_or_create_wallet(db, user.id)
    db.commit()
    return _wallet_out(db, wallet)


@router.get("/holds", summary="Open escrow and time remaining on my rentals")
def holds(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    now = datetime.utcnow()
    rows = (db.query(Rental, Node.gpu_model).join(Node, Rental.node_id == Node.id)
            .filter(Rental.renter_id == user.id, Rental.status.in_(("active", "requested")))
            .order_by(Rental.ends_at).all())
    items = []
    for rental, gpu in rows:
        through = last_valid(db, rental, min(now, rental.ends_at or now))
        minutes, amount = compute_cost(rental, through)
        items.append({"id": rental.id, "gpu": gpu, "status": rental.status,
                      "hours": rental.hours, "rate": float(rental.locked_rate),
                      "held": float(rental.max_cost), "ends_at": rental.ends_at,
                      "minutes": minutes, "estimate": float(amount)})
    return {"server_time": now, "holds": items}


@router.post("/add-funds", summary="Start a shurjoPay Sandbox test payment")
def add_funds(payload: AddFunds, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not user.is_researcher:
        raise HTTPException(403, "Researcher access required.")
    return shurjopay.checkout(db, user.id, payload.amount)


@router.get("/payments", summary="My recent sandbox checkout attempts")
def payments(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (db.query(SandboxPayment).filter_by(user_id=user.id)
            .order_by(SandboxPayment.created_at.desc()).limit(20).all())
    return [{"tran_id": p.tran_id, "status": p.status, "amount": float(p.amount),
             "created_at": p.created_at} for p in rows]


@router.post("/payments/{tran_id}/check", summary="Verify an order after a missed browser return")
def check_payment(tran_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    payment = db.get(SandboxPayment, tran_id)
    if not payment or payment.user_id != user.id:
        raise HTTPException(404, "Unknown payment.")
    return {"status": shurjopay.reconcile(db, payment)}


@router.get("/shurjopay/{event}", summary="Return from hosted shurjoPay Sandbox checkout")
def payment_return(event: Literal["return", "cancel"], order_id: str = Query(default="", max_length=64),
                   db: Session = Depends(get_db)):
    # The gateway controls the browser request. Only a server verification can change credit.
    payment = db.query(SandboxPayment).filter_by(sp_order_id=order_id).first()
    params = {"checkout": "cancel" if event == "cancel" else "pending"}
    if payment and payment.sp_order_id == order_id:
        params["payment"] = payment.tran_id
        try:
            status = shurjopay.reconcile(db, payment)
            if status != "pending":
                params["checkout"] = status
        except HTTPException:
            db.rollback()  # keep pending for the owner's Check payment action
    return RedirectResponse(config.FRONTEND_URL + "/wallet?" + urlencode(params), status_code=303,
                            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@router.post("/withdraw", response_model=WalletOut, summary="Record a test withdrawal of host earnings")
def withdraw(payload: Withdraw, db: Session = Depends(get_db), user: User = Depends(require_host)):
    begin_write(db)
    claim_request(db, user.id, payload.request_id)
    wallet = get_or_create_wallet(db, user.id, lock=True)
    amt = payload.amount
    _, available = _earnings(db, wallet)
    if available < amt:
        raise HTTPException(status_code=402, detail=f"Only ৳{available:.2f} in earnings is available.")
    wallet.balance -= amt
    record_txn(db, wallet, type="payout", amount=-payload.amount, status="settled",
               reference="Test withdrawal of host earnings")
    db.commit()
    return _wallet_out(db, wallet)


@router.get("/transactions", response_model=list[TransactionOut], summary="Transaction history (ledger)")
def transactions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    type_filter: str | None = Query(default=None, alias="type",
                                    description="topup|escrow|charge|refund|earning|reversal|payout"),
):
    wallet = get_or_create_wallet(db, user.id)
    db.commit()
    query = db.query(Transaction).filter(Transaction.wallet_id == wallet.id)
    if type_filter:
        query = query.filter(Transaction.type == type_filter)
    rows = query.order_by(Transaction.created_at.desc(), Transaction.id.desc()).all()
    return [
        {
            "id": t.id, "type": t.type, "amount": float(t.amount),
            "balance_after": float(t.balance_after), "status": t.status,
            "reference": t.reference, "rental_id": t.rental_id,
            "gateway_ref": t.gateway_ref, "created_at": t.created_at,
        }
        for t in rows
    ]
