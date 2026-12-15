"""F12 · Administration & Platform Monitoring  (Member-3)

Admin oversight of users, host requests, nodes, jobs, transactions and
complaints. Plus the user-facing endpoints to file and view complaints.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, require_admin
from models import (
    Complaint,
    HostVerificationRequest,
    Job,
    Node,
    Rental,
    Transaction,
    User,
    Wallet,
)
from routers.accounts import _request_out, _user_out, revoke_all_sessions
from schemas import (
    CapabilitiesUpdate,
    ComplaintCreate,
    ComplaintOut,
    HostRequestOut,
    RejectRequest,
    UserOut,
)

router = APIRouter(prefix="/admin", tags=["F12 · Administration"], dependencies=[Depends(require_admin)])


def _complaint_out(c: Complaint) -> dict:
    return {
        "id": c.id, "from_user_id": c.from_user_id, "about_user_id": c.about_user_id,
        "about_node_id": c.about_node_id, "subject": c.subject, "body": c.body,
        "type": c.type, "status": c.status, "created_at": c.created_at,
        "resolved_at": c.resolved_at,
    }


# ─────────────────────────── Overview ───────────────────────────
@router.get("/overview", summary="Platform overview (KPIs)")
def overview(db: Session = Depends(get_db)):
    total_users = db.query(func.count(User.id)).scalar()
    total_nodes = db.query(func.count(Node.id)).scalar()
    online_nodes = db.query(func.count(Node.id)).filter(Node.status == "online").scalar()
    active_jobs = db.query(func.count(Job.id)).filter(Job.status == "running").scalar()
    pending_hosts = db.query(func.count(HostVerificationRequest.id)).filter(
        HostVerificationRequest.status == "pending").scalar()
    open_complaints = db.query(func.count(Complaint.id)).filter(Complaint.status == "open").scalar()
    return {
        "total_users": total_users,
        "online_nodes": online_nodes,
        "total_nodes": total_nodes,
        "active_jobs": active_jobs,
        "pending_host_requests": pending_hosts,
        "open_complaints": open_complaints,
    }


# ─────────────────────────── Users ───────────────────────────
@router.get("/users", response_model=list[UserOut], summary="List / filter users")
def list_users(
    db: Session = Depends(get_db),
    capability: str | None = Query(default=None, description="researchers|hosts|pending|admins|suspended"),
    q: str | None = Query(default=None, description="Search name or email"),
):
    query = db.query(User)
    if capability == "researchers":
        query = query.filter(User.is_researcher.is_(True))
    elif capability == "hosts":
        query = query.filter(User.is_host.is_(True))
    elif capability == "pending":
        query = query.filter(User.status == "host_review")
    elif capability == "admins":
        query = query.filter(User.is_admin.is_(True))
    elif capability == "suspended":
        query = query.filter(User.status == "suspended")
    if q:
        like = f"%{q}%"
        query = query.filter((User.full_name.ilike(like)) | (User.email.ilike(like)))
    users = query.order_by(User.created_at.desc()).all()
    return [_user_out(db, u) for u in users]


@router.get("/users/{user_id}", summary="Manage user (profile + host app + jobs + wallet)")
def manage_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    host_req = (
        db.query(HostVerificationRequest)
        .filter(HostVerificationRequest.user_id == user_id)
        .order_by(HostVerificationRequest.submitted_at.desc())
        .first()
    )
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    jobs = db.query(Job).filter(Job.user_id == user_id).order_by(Job.created_at.desc()).all()
    job_rows = []
    for j in jobs:
        gpu = None
        if j.rental_id:
            r = db.get(Rental, j.rental_id)
            node = db.get(Node, r.node_id) if r else None
            gpu = node.gpu_model if node else None
        job_rows.append({"id": j.id, "name": j.name, "node_gpu_model": gpu,
                         "status": j.status, "cost": float(j.billed_cost or 0)})
    return {
        "user": _user_out(db, user),
        "host_request": _request_out(host_req) if host_req else None,
        "wallet": {
            "balance": float(wallet.balance) if wallet else 0,
            "reserved": float(wallet.reserved) if wallet else 0,
        },
        "jobs": job_rows,
    }


@router.get("/users/{user_id}/transactions", summary="One user's transaction history")
def user_transactions(user_id: int, db: Session = Depends(get_db)):
    if db.get(User, user_id) is None:
        raise HTTPException(status_code=404, detail="User not found.")
    rows = (
        db.query(Transaction).filter(Transaction.user_id == user_id)
        .order_by(Transaction.created_at.desc()).all()
    )
    return [
        {"id": t.id, "type": t.type, "amount": float(t.amount),
         "balance_after": float(t.balance_after), "status": t.status,
         "reference": t.reference, "created_at": t.created_at}
        for t in rows
    ]


def _target_user(db: Session, user_id: int, admin: User) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin.id:
        raise HTTPException(status_code=409, detail="You cannot change your own account state or admin role.")
    return user


@router.post("/users/{user_id}/suspend", summary="Suspend a user")
def suspend_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = _target_user(db, user_id, admin)
    user.status = "suspended"
    revoke_all_sessions(db, user.id)          # signs them out everywhere
    db.commit()
    return {"id": user.id, "status": user.status}


@router.post("/users/{user_id}/deactivate", summary="Deactivate a user")
def deactivate_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = _target_user(db, user_id, admin)
    user.status = "deactivated"
    revoke_all_sessions(db, user.id)
    db.commit()
    return {"id": user.id, "status": user.status}


@router.put("/users/{user_id}/capabilities", response_model=UserOut, summary="Change a user's capabilities")
def set_capabilities(user_id: int, payload: CapabilitiesUpdate, db: Session = Depends(get_db),
                     admin: User = Depends(require_admin)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if payload.is_admin is False and user.id == admin.id:
        raise HTTPException(status_code=409, detail="You cannot remove your own admin role.")
    if payload.is_host is not None:
        user.is_host = payload.is_host
    if payload.is_admin is not None:
        user.is_admin = payload.is_admin
    db.commit()
    db.refresh(user)
    return _user_out(db, user)


@router.post("/users/{user_id}/activate", summary="Reactivate a user")
def activate_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = _target_user(db, user_id, admin)
    user.status = "active"
    db.commit()
    return {"id": user.id, "status": user.status}


# ─────────────────────── Host verification ───────────────────────
@router.get("/host-requests", response_model=list[HostRequestOut], summary="Host requests")
def host_requests(db: Session = Depends(get_db),
                  status_filter: str = Query(default="pending", alias="status",
                                             description="pending|approved|rejected|all")):
    query = db.query(HostVerificationRequest)
    if status_filter != "all":
        query = query.filter(HostVerificationRequest.status == status_filter)
    reqs = query.order_by(HostVerificationRequest.submitted_at.desc()).all()
    return [_request_out(r) for r in reqs]


@router.post("/host-requests/{req_id}/approve", summary="Approve a host request")
def approve_host(req_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    req = db.get(HostVerificationRequest, req_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found.")
    if req.status != "pending":
        raise HTTPException(status_code=409, detail=f"Request already {req.status}.")
    user = db.get(User, req.user_id)
    req.status = "approved"
    req.reviewed_at = datetime.utcnow()
    req.reviewed_by = admin.id
    if user:
        user.is_host = True
        user.status = "active"
        # copy verified contact details onto the profile
        user.phone = req.phone or user.phone
        user.home_address = req.home_address or user.home_address
        user.date_of_birth = req.date_of_birth or user.date_of_birth
    db.commit()
    return {"request_id": req.id, "status": req.status, "user_id": req.user_id, "is_host": True}


@router.post("/host-requests/{req_id}/reject", summary="Reject a host request")
def reject_host(req_id: int, payload: RejectRequest, db: Session = Depends(get_db),
                admin: User = Depends(require_admin)):
    req = db.get(HostVerificationRequest, req_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found.")
    if req.status != "pending":
        raise HTTPException(status_code=409, detail=f"Request already {req.status}.")
    req.status = "rejected"
    req.reject_reason = payload.reason
    req.reviewed_at = datetime.utcnow()
    req.reviewed_by = admin.id
    user = db.get(User, req.user_id)
    if user and user.status == "host_review":
        user.status = "active"
    db.commit()
    return {"request_id": req.id, "status": req.status, "reason": payload.reason}


# ─────────────────────────── Nodes & Jobs ───────────────────────────
@router.get("/nodes", summary="All nodes on the platform")
def all_nodes(db: Session = Depends(get_db),
              status_filter: str | None = Query(default=None, alias="status")):
    query = db.query(Node)
    if status_filter:
        query = query.filter(Node.status == status_filter)
    nodes = query.order_by(Node.created_at.desc()).all()
    return [
        {"id": n.id, "gpu_model": n.gpu_model, "cpu_model": n.cpu_model,
         "vram_gb": n.vram_gb, "system_ram_gb": n.system_ram_gb,
         "host_name": n.host.full_name if n.host else None,
         "hourly_rate": float(n.hourly_rate), "status": n.status,
         "sessions_count": n.sessions_count or 0}
        for n in nodes
    ]


@router.get("/jobs", summary="All jobs on the platform")
def all_jobs(db: Session = Depends(get_db),
             status_filter: str | None = Query(default=None, alias="status")):
    query = db.query(Job)
    if status_filter:
        query = query.filter(Job.status == status_filter)
    jobs = query.order_by(Job.created_at.desc()).all()
    rows = []
    for j in jobs:
        researcher = db.get(User, j.user_id)
        gpu = host = None
        if j.rental_id:
            r = db.get(Rental, j.rental_id)
            node = db.get(Node, r.node_id) if r else None
            if node:
                gpu = node.gpu_model
                host = node.host.full_name if node.host else None
        rows.append({
            "id": j.id, "name": j.name,
            "researcher": researcher.full_name if researcher else None,
            "node_gpu_model": gpu, "host_name": host,
            "status": j.status, "billed": float(j.billed_cost or 0),
            "started_at": j.started_at,
        })
    return rows


# ─────────────────────────── Complaints (admin) ───────────────────────────
@router.get("/complaints", response_model=list[ComplaintOut], summary="All complaints")
def admin_complaints(db: Session = Depends(get_db),
                     status_filter: str = Query(default="open", alias="status",
                                                description="open|in_review|resolved|all")):
    query = db.query(Complaint)
    if status_filter != "all":
        query = query.filter(Complaint.status == status_filter)
    rows = query.order_by(Complaint.created_at.desc()).all()
    return [_complaint_out(c) for c in rows]


@router.post("/complaints/{complaint_id}/resolve", response_model=ComplaintOut,
             summary="Resolve a complaint")
def resolve_complaint(complaint_id: int, db: Session = Depends(get_db),
                      admin: User = Depends(require_admin)):
    c = db.get(Complaint, complaint_id)
    if c is None:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    c.status = "resolved"
    c.resolved_at = datetime.utcnow()
    c.resolved_by = admin.id
    db.commit()
    db.refresh(c)
    return _complaint_out(c)


# ═══════════════════════ Complaints (user-facing) ═══════════════════════
complaints_router = APIRouter(prefix="/complaints", tags=["F12 · Complaints (user)"])


@complaints_router.post("", response_model=ComplaintOut, status_code=201, summary="File a complaint")
def file_complaint(payload: ComplaintCreate, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    c = Complaint(
        from_user_id=user.id,
        about_user_id=payload.about_user_id,
        about_node_id=payload.about_node_id,
        subject=payload.subject,
        body=payload.body,
        type=payload.type,
        status="open",
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return _complaint_out(c)


@complaints_router.get("", response_model=list[ComplaintOut], summary="My complaints")
def my_complaints(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(Complaint).filter(Complaint.from_user_id == user.id)
        .order_by(Complaint.created_at.desc()).all()
    )
    return [_complaint_out(c) for c in rows]
