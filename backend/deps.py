"""Who is calling? Session-token auth + capability guards (shared infrastructure).

Sign-in (Google OAuth) issues a session token; every request sends it as
`Authorization: Bearer <token>`. With DEV_LOGIN=true (local development only) the
old `X-User-Id` header is still accepted so the Postman collections keep working.
"""
import hashlib
from datetime import datetime, timedelta

from fastapi import Depends, Header, HTTPException, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from config import DEV_LOGIN
from database import get_db
from models import User, UserSession

BLOCKED_STATES = {
    "suspended": "Your account is suspended. Contact an administrator.",
    "deactivated": "This account has been deactivated.",
}


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def check_account_state(user: User) -> None:
    if user.status in BLOCKED_STATES:
        raise HTTPException(status_code=403, detail=BLOCKED_STATES[user.status])


def get_current_session(
    request: Request,
    credentials=Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db),
) -> UserSession | None:
    """The caller's session row (None when authenticated by the dev header)."""
    if credentials is None:
        return None
    token = credentials.credentials.strip()
    sess = db.query(UserSession).filter(UserSession.token_hash == hash_token(token)).first()
    now = datetime.utcnow()
    if sess is None or sess.revoked_at is not None or sess.expires_at < now:
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.")
    # Local and hosted instances can use the same database.
    if sess.method == "dev" and not DEV_LOGIN:
        raise HTTPException(status_code=401, detail="Please sign in with Google.")
    if now - (sess.last_seen_at or now) > timedelta(minutes=1):
        sess.last_seen_at = now
        db.commit()
    return sess


def get_current_user(
    sess: UserSession | None = Depends(get_current_session),
    x_user_id: int | None = Header(default=None, alias="X-User-Id"),
    db: Session = Depends(get_db),
) -> User:
    if sess is not None:
        user = db.get(User, sess.user_id)
    elif DEV_LOGIN and x_user_id is not None:
        user = db.get(User, x_user_id)
    else:
        raise HTTPException(status_code=401, detail="Please sign in.")
    if user is None:
        raise HTTPException(status_code=401, detail="Unknown user. Please sign in again.")
    check_account_state(user)
    return user


def require_host(user: User = Depends(get_current_user)) -> User:
    if not user.is_host:
        raise HTTPException(status_code=403,
                            detail="Host capability required. Apply under Account → Capabilities.")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin capability required.")
    return user


def get_agent_node(
    x_agent_key: str | None = Header(default=None, alias="X-Agent-Key"),
    db: Session = Depends(get_db),
):
    """The node a worker agent belongs to, identified by the node's API key."""
    from models import Node  # local import keeps the user-auth section above self-contained

    if not x_agent_key:
        raise HTTPException(status_code=401, detail="Missing X-Agent-Key header.")
    node = db.query(Node).filter(Node.agent_api_key == x_agent_key).first()
    if node is None or node.status == "removed":
        raise HTTPException(status_code=401, detail="Unknown or revoked agent API key.")
    return node
