"""Pydantic models for Member-3 (F2 Accounts/RBAC, F12 Admin)."""
import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


# ───────────────────────── F2 · Accounts ─────────────────────────
class AccountCreate(BaseModel):
    """Stands in for the Google OAuth callback that provisions a user."""
    email: EmailStr
    full_name: str
    avatar_url: str | None = None
    google_sub: str | None = None


PAYOUT_METHODS = ("bKash", "Nagad", "Bank transfer")


def _clean_phone(v: str | None) -> str | None:
    """Accept Bangladeshi mobile numbers like 01712345678 / +880 1712-345678."""
    if v is None or not v.strip():
        return None
    digits = re.sub(r"[\s\-()]", "", v)
    if not re.fullmatch(r"(\+?880|0)1[3-9]\d{8}", digits):
        raise ValueError("Enter a valid Bangladeshi mobile number, e.g. 01712345678.")
    return v.strip()


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    home_address: str | None = Field(default=None, max_length=300)
    avatar_url: str | None = Field(default=None, max_length=500)

    _phone = field_validator("phone")(_clean_phone)


class BecomeHost(BaseModel):
    legal_name: str = Field(min_length=2, max_length=150)
    national_id: str
    phone: str = Field(max_length=30)
    home_address: str = Field(min_length=5, max_length=300)
    date_of_birth: str | None = Field(default=None, max_length=20)
    nid_photo_url: str | None = Field(default=None, max_length=500)
    payout_method: str                 # bKash | Nagad | Bank transfer
    payout_account: str = Field(min_length=5, max_length=60)

    _phone = field_validator("phone")(_clean_phone)

    @field_validator("national_id")
    @classmethod
    def _nid(cls, v: str) -> str:
        v = v.replace(" ", "")
        if not re.fullmatch(r"\d{10}|\d{13}|\d{17}", v):
            raise ValueError("National ID must be 10, 13 or 17 digits.")
        return v

    @field_validator("payout_method")
    @classmethod
    def _payout(cls, v: str) -> str:
        if v not in PAYOUT_METHODS:
            raise ValueError(f"Payout method must be one of: {', '.join(PAYOUT_METHODS)}.")
        return v


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    avatar_url: str | None = None
    phone: str | None = None
    home_address: str | None = None
    date_of_birth: str | None = None
    is_researcher: bool
    is_host: bool
    is_admin: bool
    status: str
    google_linked: bool = False
    wallet_balance: float | None = None
    created_at: datetime | None = None


class SessionOut(BaseModel):
    id: int
    method: str
    user_agent: str | None = None
    ip_address: str | None = None
    created_at: datetime | None = None
    last_seen_at: datetime | None = None
    is_current: bool


class CapabilitiesOut(BaseModel):
    user_id: int
    is_researcher: bool
    is_host: bool
    is_admin: bool
    status: str
    active_capabilities: list[str]


class HostRequestOut(BaseModel):
    id: int
    user_id: int
    legal_name: str
    national_id_masked: str
    phone: str | None = None
    home_address: str | None = None
    payout_method: str
    payout_account: str
    status: str
    reject_reason: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
    reviewed_by: int | None = None


# ───────────────────────── F12 · Admin ─────────────────────────
class CapabilitiesUpdate(BaseModel):
    """Only an administrator may change these (F2)."""
    is_host: bool | None = None
    is_admin: bool | None = None


class RejectRequest(BaseModel):
    reason: str = Field(min_length=1)


class ComplaintCreate(BaseModel):
    subject: str
    body: str | None = None
    type: str = "other"                # billing | host | specs | drive | other
    about_user_id: int | None = None
    about_node_id: int | None = None


class ComplaintOut(BaseModel):
    id: int
    from_user_id: int
    about_user_id: int | None = None
    about_node_id: int | None = None
    subject: str
    body: str | None = None
    type: str
    status: str
    created_at: datetime | None = None
    resolved_at: datetime | None = None
