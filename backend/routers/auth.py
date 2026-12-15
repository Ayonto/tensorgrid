"""Sign-in · Google OAuth (shared infrastructure, set up by Member-3).

The browser gets a Google ID token from Google Identity Services and posts it
here. We verify it with Google's public keys, create the account on first
sign-in (always as a Researcher — no approval needed) and return our own
session token. Developer sign-in exists only when DEV_LOGIN=true.
"""
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config import DEV_LOGIN, GOOGLE_CLIENT_ID, SESSION_DAYS
from database import get_db
from deps import check_account_state, get_current_session, get_current_user, hash_token
from models import User, UserSession, Wallet

router = APIRouter(prefix="/auth", tags=["Sign-in (Google OAuth)"])


class GoogleLogin(BaseModel):
    credential: str          # the ID token (JWT) from Google Identity Services


class DevLogin(BaseModel):
    user_id: int


def me_out(user: User) -> dict:
    """Minimal identity the app shell needs on every page."""
    return {
        "id": user.id, "email": user.email, "full_name": user.full_name,
        "avatar_url": user.avatar_url, "status": user.status,
        "is_researcher": user.is_researcher, "is_host": user.is_host,
        "is_admin": user.is_admin,
    }


def _start_session(db: Session, user: User, request: Request, method: str) -> dict:
    check_account_state(user)
    token = secrets.token_urlsafe(32)
    now = datetime.utcnow()
    db.add(UserSession(
        user_id=user.id, token_hash=hash_token(token), method=method,
        user_agent=(request.headers.get("user-agent") or "")[:300],
        ip_address=request.client.host if request.client else None,
        created_at=now, last_seen_at=now, expires_at=now + timedelta(days=SESSION_DAYS),
    ))
    db.commit()
    return {"token": token, "user": me_out(user)}


def _verify_google(credential: str) -> dict:
    # Imported here so the app still starts if google-auth is missing and only
    # developer sign-in is being used.
    from google.auth.transport import requests as google_requests
    from google.oauth2 import id_token

    try:
        # Allow a small clock difference between the API host and Google at sign-in.
        return id_token.verify_oauth2_token(
            credential, google_requests.Request(), GOOGLE_CLIENT_ID, clock_skew_in_seconds=5
        )
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=f"Google sign-in could not be verified: {exc}")


@router.get("/config", summary="Which sign-in methods are enabled")
def auth_config():
    return {"google_client_id": GOOGLE_CLIENT_ID or None, "dev_login": DEV_LOGIN}


@router.post("/google", summary="Sign in with a Google ID token")
def google_login(payload: GoogleLogin, request: Request, db: Session = Depends(get_db)):
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured on this server.")
    info = _verify_google(payload.credential)
    if not info.get("email_verified"):
        raise HTTPException(status_code=401, detail="Your Google email address is not verified.")

    sub, email = info["sub"], info["email"].lower()
    user = db.query(User).filter(User.google_sub == sub).first()
    if user is None:
        # first Google sign-in: link an existing account with this email, or create one
        user = db.query(User).filter(User.email == email).first()
        if user is None:
            user = User(email=email, full_name=info.get("name") or email.split("@")[0],
                        is_researcher=True, is_host=False, is_admin=False, status="active")
            db.add(user)
            db.flush()
            db.add(Wallet(user_id=user.id, balance=0, reserved=0, currency="BDT"))
        user.google_sub = sub
    if info.get("picture"):
        user.avatar_url = info["picture"]
    db.commit()
    return _start_session(db, user, request, "google")


@router.get("/dev-users", summary="[dev only] Users available for developer sign-in")
def dev_users(db: Session = Depends(get_db)):
    if not DEV_LOGIN:
        raise HTTPException(status_code=404, detail="Not found.")
    return [me_out(u) for u in db.query(User).order_by(User.id).all()]


@router.post("/dev-login", summary="[dev only] Sign in as an existing user without Google")
def dev_login(payload: DevLogin, request: Request, db: Session = Depends(get_db)):
    if not DEV_LOGIN:
        raise HTTPException(status_code=404, detail="Not found.")
    user = db.get(User, payload.user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    return _start_session(db, user, request, "dev")


@router.get("/me", summary="Who am I (identity + capabilities)")
def whoami(user: User = Depends(get_current_user)):
    return me_out(user)


@router.post("/logout", summary="Sign out of this device")
def logout(sess: UserSession | None = Depends(get_current_session), db: Session = Depends(get_db)):
    if sess is not None:
        sess.revoked_at = datetime.utcnow()
        db.commit()
    return {"signed_out": True}
