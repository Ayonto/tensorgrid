"""F1 · GPU Marketplace & Compute Node Management  (Member-1)

Researchers discover/compare nodes; hosts register and manage machines.
"""
import io
from pathlib import Path
import secrets
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from billing import available_node_ids, lock_node
from database import get_db
from deps import get_current_user, require_host
from models import Node, NodeVerification, Rental, User, WorkspaceViolation
from schemas import NodeCreate, NodeOwner, NodePublic, NodeUpdate
from verification import check_out, registered, request_check

router = APIRouter(prefix="/nodes", tags=["F1 · Marketplace & Nodes"])

HIDDEN = ("flagged", "removed")   # flagged by an admin / removed by its host

SORTS = {
    "price_asc": Node.hourly_rate.asc(),
    "price_desc": Node.hourly_rate.desc(),
    "vram_desc": Node.vram_gb.desc(),
    "vram_asc": Node.vram_gb.asc(),
}


def _host_reputation(db: Session, host_ids: set[int]) -> dict[int, tuple[float | None, int]]:
    """host_id -> (reliability %, total sessions) across all of that host's nodes."""
    if not host_ids:
        return {}
    rows = (
        db.query(Node.host_id, func.sum(Node.sessions_count), func.sum(Node.interrupted_count))
        .filter(Node.host_id.in_(host_ids)).group_by(Node.host_id).all()
    )
    out = {}
    for host_id, sessions, interrupted in rows:
        sessions, interrupted = int(sessions or 0), int(interrupted or 0)
        score = round(100 * (sessions - interrupted) / sessions, 1) if sessions else None
        out[host_id] = (score, sessions)
    return out


def _serialize(node: Node, *, with_key: bool = False, reputation: tuple | None = None, available=False) -> dict:
    score, host_sessions = reputation or (None, 0)
    data = {
        "id": node.id,
        "host_id": node.host_id,
        "host_name": node.host.full_name if node.host else None,
        "gpu_model": node.gpu_model,
        "vram_gb": node.vram_gb,
        "cpu_model": node.cpu_model,
        "cpu_cores": node.cpu_cores,
        "system_ram_gb": node.system_ram_gb,
        "free_disk_gb": node.free_disk_gb,
        "python_versions": node.python_versions or [],
        "hourly_rate": float(node.hourly_rate),
        "temperature_limit_c": node.temperature_limit_c,
        "accept_new_rentals": node.accept_new_rentals,
        "auto_accept": node.auto_accept,
        "rental_available": available,
        "verification_status": node.verification_status,
        "status": node.status,
        "cuda_version": node.cuda_version,
        "driver_version": node.driver_version,
        "sessions_count": node.sessions_count or 0,
        "interrupted_count": node.interrupted_count or 0,
        "host_reliability": score,
        "host_sessions": host_sessions,
        "created_at": node.created_at,
    }
    if with_key:
        data["agent_api_key"] = node.agent_api_key
        data["work_path"] = node.work_path
    return data


@router.get("", response_model=list[NodePublic], summary="Browse the marketplace")
def list_nodes(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
    min_vram: int | None = Query(default=None, ge=0, description="Minimum VRAM in GB"),
    max_price: float | None = Query(default=None, gt=0, description="Max BDT/hr"),
    q: str | None = Query(default=None, max_length=100, description="Search GPU model"),
    online_only: bool = Query(default=False, description="Only online nodes accepting rentals"),
    sort: str = Query(default="price_asc", pattern="^(price_asc|price_desc|vram_desc|vram_asc)$"),
):
    query = db.query(Node).filter(Node.status.notin_(HIDDEN))
    if min_vram is not None:
        query = query.filter(Node.vram_gb >= min_vram)
    if max_price is not None:
        query = query.filter(Node.hourly_rate <= max_price)
    if q:
        query = query.filter(Node.gpu_model.ilike(f"%{q}%"))
    if online_only:
        query = query.filter(Node.status == "online", Node.accept_new_rentals.is_(True))
    nodes = query.order_by(SORTS[sort], Node.id.asc()).all()
    rep = _host_reputation(db, {n.host_id for n in nodes})
    ready = available_node_ids(db, nodes)
    return [_serialize(n, reputation=rep.get(n.host_id), available=n.id in ready) for n in nodes]


@router.get("/mine", response_model=list[NodeOwner], summary="My Nodes (host)")
def my_nodes(db: Session = Depends(get_db), host: User = Depends(require_host), include_keys: bool = True):
    nodes = (db.query(Node).filter(Node.host_id == host.id, Node.status != "removed")
             .order_by(Node.created_at.desc()).all())
    rep = _host_reputation(db, {host.id}).get(host.id)
    ready = available_node_ids(db, nodes)
    return [_serialize(n, with_key=include_keys, reputation=rep, available=n.id in ready) for n in nodes]


@router.get("/worker-agent.zip", summary="Download the worker with setup instructions")
def worker_agent(_: User = Depends(require_host)):
    # Never archive a working directory, private config, host credentials or jobs.
    folder = Path(__file__).resolve().parents[2] / "agent"
    files = ("agent.py", "metrics.py", "hardware.py", "sandbox.py", "execution.py", "guard_boot.py",
             "recovery.py", "requirements.txt", "CONNECT.md")
    archive = io.BytesIO()
    with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
        for name in files:
            path = folder / name
            if not path.is_file() or path.is_symlink():
                raise HTTPException(503, "The worker package is incomplete. Contact the server administrator.")
            bundle.write(path, name)
    return Response(archive.getvalue(), media_type="application/zip", headers={
        "Content-Disposition": 'attachment; filename="tensorgrid-agent.zip"', "Cache-Control": "no-store",
    })


def _own_node(node, host):
    if not node or node.status == "removed" or node.host_id != host.id:
        raise HTTPException(404, "Node not found.")
    return node


@router.get("/{node_id}/verification", summary="Compare registered resources with worker reports")
def verification(node_id: int, db: Session = Depends(get_db), host: User = Depends(require_host),
                 limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0)):
    node = _own_node(db.get(Node, node_id), host)
    checks = (db.query(NodeVerification).filter_by(node_id=node.id)
              .order_by(NodeVerification.checked_at.desc(), NodeVerification.id.desc())
              .offset(offset).limit(limit + 1).all())
    return {"node_id": node.id, "registered": registered(node), "status": node.verification_status,
            "current": check_out(node.verification) if node.verification else None,
            "history": [check_out(row) for row in checks[:limit]], "more": len(checks) > limit}


@router.post("/{node_id}/verification", summary="Require a fresh worker report to verify this node")
def reverify(node_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    node = _own_node(lock_node(db, node_id), host)
    result = check_out(request_check(db, node))
    db.commit()
    return result


@router.get("/{node_id}", response_model=NodePublic, summary="Node detail")
def get_node(node_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    node = db.get(Node, node_id)
    if node is None or node.status in HIDDEN:
        raise HTTPException(status_code=404, detail="Node not found.")
    return _serialize(node, reputation=_host_reputation(db, {node.host_id}).get(node.host_id),
                      available=node.id in available_node_ids(db, [node]))


@router.post("", response_model=NodeOwner, status_code=status.HTTP_201_CREATED,
             summary="Register a compute node (host)")
def register_node(payload: NodeCreate, db: Session = Depends(get_db), host: User = Depends(require_host)):
    node = Node(
        host_id=host.id,
        gpu_model=payload.gpu_model,
        vram_gb=payload.vram_gb,
        cpu_model=payload.cpu_model,
        cpu_cores=payload.cpu_cores,
        system_ram_gb=payload.system_ram_gb,
        work_path=payload.work_path,
        free_disk_gb=payload.free_disk_gb,
        python_versions=payload.python_versions,
        hourly_rate=payload.hourly_rate,
        temperature_limit_c=payload.temperature_limit_c,
        accept_new_rentals=payload.accept_new_rentals,
        auto_accept=payload.auto_accept,
        status="offline",  # stays offline until the worker agent's first heartbeat
        agent_api_key="tg_live_" + secrets.token_hex(8),
    )
    db.add(node)
    db.commit()
    db.refresh(node)
    return _serialize(node, with_key=True)


@router.put("/{node_id}", response_model=NodeOwner, summary="Edit a node (host, owner)")
def update_node(node_id: int, payload: NodeUpdate, db: Session = Depends(get_db),
                host: User = Depends(require_host)):
    node = lock_node(db, node_id)
    if node.status == "removed":
        raise HTTPException(status_code=404, detail="Node not found.")
    if node.host_id != host.id:
        raise HTTPException(status_code=403, detail="You can only edit your own nodes.")
    before = registered(node)
    for field, value in payload.model_dump(exclude_unset=True).items():
        if value is None and field != "temperature_limit_c":
            raise HTTPException(422, f"{field} cannot be null.")
        setattr(node, field, value)
    if before != registered(node):
        request_check(db, node, reason="edited")
    db.commit()
    db.refresh(node)
    return _serialize(node, with_key=True, available=node.id in available_node_ids(db, [node]))


@router.delete("/{node_id}", summary="Remove a node (host, owner)")
def delete_node(node_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    node = lock_node(db, node_id)
    if node.status == "removed":
        raise HTTPException(status_code=404, detail="Node not found.")
    if node.host_id != host.id:
        raise HTTPException(status_code=403, detail="You can only delete your own nodes.")
    open_rentals = db.query(Rental).filter(Rental.node_id == node_id,
                                           Rental.status.in_(("requested", "active"))).count()
    if open_rentals:
        raise HTTPException(status_code=409,
                            detail="This node has requested or active rentals. Stop accepting new "
                                   "rentals and wait for them to finish before removing it.")
    has_history = (db.query(Rental).filter(Rental.node_id == node_id).count()
                   or db.query(WorkspaceViolation).filter(WorkspaceViolation.node_id == node_id).count())
    if has_history or node.verification is not None:
        # keep the row so past rentals/billing still point at it; delist it and revoke its agent key
        node.status, node.accept_new_rentals, node.agent_api_key = "removed", False, None
    else:
        db.delete(node)
    db.commit()
    return {"deleted": True, "id": node_id}
