"""Shared money helpers for Member-2 (Wallet F7 + Rentals F11).

Both features live in the finance domain, so the escrow/ledger primitives
live here and are reused by the full application's billing later.

Money model:
  * wallet.balance  = spendable BDT
  * wallet.reserved = BDT held in escrow for active/requested rentals
  Reserving moves money balance -> reserved; releasing moves it back.
Every movement writes one immutable Transaction row.
"""
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from models import Transaction, Wallet


def get_or_create_wallet(db: Session, user_id: int) -> Wallet:
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if wallet is None:
        wallet = Wallet(user_id=user_id, balance=0, reserved=0, currency="BDT")
        db.add(wallet)
        db.flush()  # assign id without a full commit
    return wallet


def record_txn(db: Session, wallet: Wallet, *, type: str, amount: float, status: str,
               reference: str | None = None, rental_id: int | None = None,
               gateway_ref: str | None = None) -> Transaction:
    """Log a movement. Caller must have already adjusted wallet.balance/reserved."""
    txn = Transaction(
        wallet_id=wallet.id,
        user_id=wallet.user_id,
        type=type,
        amount=Decimal(str(amount)),
        balance_after=wallet.balance,
        status=status,
        reference=reference,
        rental_id=rental_id,
        gateway_ref=gateway_ref,
    )
    db.add(txn)
    db.flush()
    return txn


def reserve_escrow(db: Session, wallet: Wallet, amount: float, *, reference: str,
                   rental_id: int | None = None) -> Transaction:
    amt = Decimal(str(amount))
    if wallet.balance < amt:
        raise HTTPException(
            status_code=402,
            detail=f"Insufficient balance: need ৳{amt}, available ৳{wallet.balance}.",
        )
    wallet.balance -= amt
    wallet.reserved += amt
    return record_txn(db, wallet, type="escrow", amount=-float(amt), status="held",
                      reference=reference, rental_id=rental_id)


def release_escrow(db: Session, wallet: Wallet, amount: float, *, reference: str,
                   rental_id: int | None = None) -> Transaction:
    """Return held funds to spendable balance (cancel / decline / unused time)."""
    amt = Decimal(str(amount))
    wallet.reserved -= amt
    if wallet.reserved < 0:
        wallet.reserved = Decimal("0")
    wallet.balance += amt
    return record_txn(db, wallet, type="refund", amount=float(amt), status="settled",
                      reference=reference, rental_id=rental_id)


def credit_earning(db: Session, wallet: Wallet, amount: float, *, reference: str,
                   rental_id: int | None = None) -> Transaction:
    """Pay a host for compute actually used."""
    amt = Decimal(str(amount))
    wallet.balance += amt
    return record_txn(db, wallet, type="earning", amount=float(amt), status="settled",
                      reference=reference, rental_id=rental_id)
