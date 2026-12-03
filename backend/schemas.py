"""Pydantic models for Member-2 (F7 Wallet, F11 Rentals)."""
from datetime import datetime

from pydantic import BaseModel, Field


# ───────────────────────── F7 · Wallet ─────────────────────────
class WalletOut(BaseModel):
    user_id: int
    balance: float
    reserved: float
    currency: str
    spent_this_month: float = 0
    host_earnings: float = 0


class AddFunds(BaseModel):
    amount: float = Field(gt=0, description="BDT to top up")


class Withdraw(BaseModel):
    amount: float = Field(gt=0, description="BDT to withdraw from balance")


class TransactionOut(BaseModel):
    id: int
    type: str
    amount: float
    balance_after: float
    status: str
    reference: str | None = None
    rental_id: int | None = None
    gateway_ref: str | None = None
    created_at: datetime | None = None


# ───────────────────────── F11 · Rentals ─────────────────────────
class RentalCreate(BaseModel):
    node_id: int
    hours: int = Field(ge=1, description="Whole hours only")
    start_mode: str = "now"  # now | scheduled


class ExtendRental(BaseModel):
    hours: int = Field(ge=1)


class CompleteRental(BaseModel):
    used_minutes: int | None = Field(default=None, ge=0,
                                      description="Actual minutes used; defaults to full rental")


class PricingUpdate(BaseModel):
    hourly_rate: float | None = Field(default=None, gt=0)
    accept_new_rentals: bool | None = None


class RentalOut(BaseModel):
    id: int
    node_id: int
    node_gpu_model: str | None = None
    host_name: str | None = None
    renter_id: int
    hours: int
    locked_rate: float
    max_cost: float
    status: str
    start_mode: str
    started_at: datetime | None = None
    ends_at: datetime | None = None
    used_minutes: int
    actual_cost: float
    created_at: datetime | None = None
