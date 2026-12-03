"""F7 · Wallet, Escrow & Compute Billing  (Member-2)

One BDT wallet per user, shared across Researcher and Host modes.
Top-ups run through SSLCommerz in the full app; here the sandbox payment is
recorded as a verified top-up (the real gateway call is the third-party part).
"""
from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models import Transaction, User, Wallet
from billing import get_or_create_wallet, record_txn
from schemas import AddFunds, TransactionOut, WalletOut, Withdraw

router = APIRouter(prefix="/wallet", tags=["F7 · Wallet & Billing"])


def _wallet_out(db: Session, wallet: Wallet) -> dict:
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    spent = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.wallet_id == wallet.id,
        Transaction.type == "charge",
        Transaction.created_at >= month_start,
    ).scalar()
    earned = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.wallet_id == wallet.id,
        Transaction.type == "earning",
    ).scalar()
    return {
        "user_id": wallet.user_id,
        "balance": float(wallet.balance),
        "reserved": float(wallet.reserved),
        "currency": wallet.currency,
        "spent_this_month": abs(float(spent or 0)),
        "host_earnings": float(earned or 0),
    }


@router.get("", response_model=WalletOut, summary="Wallet overview")
def get_wallet(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    wallet = get_or_create_wallet(db, user.id)
    db.commit()
    return _wallet_out(db, wallet)


@router.post("/add-funds", response_model=WalletOut, summary="Add funds (SSLCommerz sandbox)")
def add_funds(payload: AddFunds, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    wallet = get_or_create_wallet(db, user.id)
    wallet.balance += Decimal(str(payload.amount))
    # In the full app this gateway_ref comes back from SSLCommerz after checkout.
    gateway_ref = f"SB-{int(datetime.utcnow().timestamp())}"
    record_txn(db, wallet, type="topup", amount=payload.amount, status="verified",
               reference=f"SSLCommerz {gateway_ref}", gateway_ref=gateway_ref)
    db.commit()
    return _wallet_out(db, wallet)


@router.post("/withdraw", response_model=WalletOut, summary="Withdraw earnings")
def withdraw(payload: Withdraw, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    wallet = get_or_create_wallet(db, user.id)
    amt = Decimal(str(payload.amount))
    if wallet.balance < amt:
        raise HTTPException(status_code=402, detail=f"Insufficient balance (৳{wallet.balance}).")
    wallet.balance -= amt
    record_txn(db, wallet, type="payout", amount=-payload.amount, status="settled",
               reference="Withdrawal to payout method")
    db.commit()
    return _wallet_out(db, wallet)


@router.get("/transactions", response_model=list[TransactionOut], summary="Transaction history (ledger)")
def transactions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    type_filter: str | None = Query(default=None, alias="type",
                                    description="topup|escrow|charge|refund|earning|payout"),
):
    wallet = get_or_create_wallet(db, user.id)
    db.commit()
    query = db.query(Transaction).filter(Transaction.wallet_id == wallet.id)
    if type_filter:
        query = query.filter(Transaction.type == type_filter)
    rows = query.order_by(Transaction.created_at.desc()).all()
    return [
        {
            "id": t.id, "type": t.type, "amount": float(t.amount),
            "balance_after": float(t.balance_after), "status": t.status,
            "reference": t.reference, "rental_id": t.rental_id,
            "gateway_ref": t.gateway_ref, "created_at": t.created_at,
        }
        for t in rows
    ]
