"""F2 · Role-Based Access Control & Multi-Capability Accounts  (Member-3)

Everyone signs in with Google as a Researcher (see routers/auth.py). To also
become a Host, a user submits an identity-verification request that an admin
reviews. Users manage their profile and their signed-in sessions here.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from config import DEV_LOGIN
from database import get_db
from deps import get_current_session, get_current_user
from models import HostVerificationRequest, User, UserSession, Wallet
from schemas import (
    AccountCreate,
    BecomeHost,
    CapabilitiesOut,
    HostRequestOut,
    ProfileUpdate,
    SessionOut,
    UserOut,
)

router = APIRouter(prefix="/accounts", tags=["F2 · Accounts & RBAC"])


def mask_nid(nid: str) -> str:
    digits = (nid or "").strip()
    if len(digits) <= 4:
        return digits
    return "*" * (len(digits) - 4) + digits[-4:]


def _user_out(db: Session, user: User) -> dict:
    wallet = db.query(Wallet).filter(Wallet.user_id == user.id).first()
    return {
        "id": user.id, "email": user.email, "full_name": user.full_name,
        "avatar_url": user.avatar_url, "phone": user.phone,
        "home_address": user.home_address, "date_of_birth": user.date_of_birth,
        "is_researcher": user.is_researcher, "is_host": user.is_host,
        "is_admin": user.is_admin, "status": user.status,
        "google_linked": bool(user.google_sub),
        "wallet_balance": float(wallet.balance) if wallet else None,
        "created_at": user.created_at,
    }


def _request_out(r: HostVerificationRequest) -> dict:
    return {
        "id": r.id, "user_id": r.user_id, "legal_name": r.legal_name,
        "national_id_masked": mask_nid(r.national_id), "phone": r.phone,
        "home_address": r.home_address, "payout_method": r.payout_method,
        "payout_account": r.payout_account, "status": r.status,
        "reject_reason": r.reject_reason, "submitted_at": r.submitted_at,
        "reviewed_at": r.reviewed_at, "reviewed_by": r.reviewed_by,
    }


@router.post("", response_model=UserOut, status_code=201,
             summary="[dev only] Create account without Google")
def create_account(payload: AccountCreate, db: Session = Depends(get_db)):
    """Developer stand-in for the Google sign-in (POST /auth/google) — only when
    DEV_LOGIN=true. The returned `id` can be sent as the X-User-Id header.
    """
    if not DEV_LOGIN:
        raise HTTPException(status_code=404, detail="Accounts are created by signing in with Google.")
    user = db.query(User).filter(User.email == str(payload.email)).first()
    if user is None:
        user = User(
            email=str(payload.email),
            full_name=payload.full_name,
            avatar_url=payload.avatar_url,
            google_sub=payload.google_sub,
            is_researcher=True,
            status="active",
        )
        db.add(user)
        db.flush()
        db.add(Wallet(user_id=user.id, balance=0, reserved=0, currency="BDT"))
    db.commit()
    db.refresh(user)
    return _user_out(db, user)


@router.get("/me", response_model=UserOut, summary="My profile")
def get_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _user_out(db, user)


@router.put("/me", response_model=UserOut, summary="Update my profile")
def update_me(payload: ProfileUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return _user_out(db, user)


@router.get("/capabilities", response_model=CapabilitiesOut, summary="My capabilities (RBAC)")
def capabilities(user: User = Depends(get_current_user)):
    active = []
    if user.is_researcher:
        active.append("Researcher")
    if user.is_host:
        active.append("Host")
    if user.is_admin:
        active.append("Admin")
    return {
        "user_id": user.id, "is_researcher": user.is_researcher,
        "is_host": user.is_host, "is_admin": user.is_admin,
        "status": user.status, "active_capabilities": active,
    }


@router.post("/become-host", response_model=HostRequestOut, status_code=201,
             summary="Submit host verification request")
def become_host(payload: BecomeHost, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.is_host:
        raise HTTPException(status_code=409, detail="You are already a host.")
    existing = (
        db.query(HostVerificationRequest)
        .filter(HostVerificationRequest.user_id == user.id,
                HostVerificationRequest.status == "pending")
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="You already have a pending host request.")
    req = HostVerificationRequest(
        user_id=user.id,
        legal_name=payload.legal_name,
        national_id=payload.national_id,
        phone=payload.phone,
        home_address=payload.home_address,
        date_of_birth=payload.date_of_birth,
        nid_photo_url=payload.nid_photo_url,
        payout_method=payload.payout_method,
        payout_account=payload.payout_account,
        status="pending",
    )
    db.add(req)
    user.status = "host_review"
    db.commit()
    db.refresh(req)
    return _request_out(req)


@router.get("/host-request", response_model=HostRequestOut, summary="My latest host request")
def my_host_request(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    req = (
        db.query(HostVerificationRequest)
        .filter(HostVerificationRequest.user_id == user.id)
        .order_by(HostVerificationRequest.submitted_at.desc())
        .first()
    )
    if req is None:
        raise HTTPException(status_code=404, detail="No host request submitted.")
    return _request_out(req)


@router.delete("/me", summary="Deactivate my account (danger zone)")
def deactivate_me(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Soft deactivation — preserves ledger/rental history instead of hard delete.
    user.status = "deactivated"
    revoke_all_sessions(db, user.id)
    db.commit()
    return {"deactivated": True, "id": user.id}


# ─────────────────────────── Sessions (Security tab) ───────────────────────────
def revoke_all_sessions(db: Session, user_id: int, keep_id: int | None = None) -> int:
    """Sign a user out everywhere (except `keep_id`). Caller commits."""
    q = db.query(UserSession).filter(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
    if keep_id is not None:
        q = q.filter(UserSession.id != keep_id)
    return q.update({UserSession.revoked_at: datetime.utcnow()}, synchronize_session=False)


@router.get("/sessions", response_model=list[SessionOut], summary="My active sign-in sessions")
def my_sessions(db: Session = Depends(get_db), user: User = Depends(get_current_user),
                current: UserSession | None = Depends(get_current_session)):
    rows = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None),
                UserSession.expires_at > datetime.utcnow())
        .order_by(UserSession.last_seen_at.desc()).all()
    )
    return [{"id": s.id, "method": s.method, "user_agent": s.user_agent, "ip_address": s.ip_address,
             "created_at": s.created_at, "last_seen_at": s.last_seen_at,
             "is_current": current is not None and s.id == current.id} for s in rows]


@router.delete("/sessions/{session_id}", summary="Sign out one of my sessions")
def revoke_session(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sess = db.get(UserSession, session_id)
    if sess is None or sess.user_id != user.id:      # never reveal other users' sessions
        raise HTTPException(status_code=404, detail="Session not found.")
    sess.revoked_at = sess.revoked_at or datetime.utcnow()
    db.commit()
    return {"revoked": True, "id": session_id}


@router.post("/sessions/revoke-others", summary="Sign out of all other sessions")
def revoke_other_sessions(db: Session = Depends(get_db), user: User = Depends(get_current_user),
                          current: UserSession | None = Depends(get_current_session)):
    count = revoke_all_sessions(db, user.id, keep_id=current.id if current else None)
    db.commit()
    return {"revoked": count}
