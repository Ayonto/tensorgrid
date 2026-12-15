"""F5 · Host Worker Agent & Hardware Telemetry  (Member-2)

The worker agent (agent/agent.py) runs on the host's machine with the node's API
key (header X-Agent-Key). It reports GPU / VRAM / CPU / RAM usage and GPU
temperature every few seconds; those reports decide whether the node is online,
busy, throttled or offline (see node_health.py). The agent also picks up jobs
queued on its node and reports how they ended.

Hosts read the reports here: current values, recent history and node state.
"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

import node_health
from database import get_db
from deps import get_agent_node, get_current_user, require_host
from models import Job, Node, NodeTelemetry, Rental, User
from schemas import HeartbeatIn, JobFinishIn

router = APIRouter(tags=["F5 · Worker Agent & Telemetry"])

MAX_POINTS = 240      # history is thinned to at most this many points per request


def _sample(t: NodeTelemetry | None) -> dict | None:
    if t is None:
        return None
    return {
        "at": t.reported_at, "gpu_util_pct": t.gpu_util_pct, "vram_used_gb": t.vram_used_gb,
        "vram_total_gb": t.vram_total_gb, "gpu_temp_c": t.gpu_temp_c, "cpu_util_pct": t.cpu_util_pct,
        "ram_used_gb": t.ram_used_gb, "ram_total_gb": t.ram_total_gb, "simulated": t.simulated,
        "gpu_name": t.gpu_name,
    }


def _latest(db: Session, node_id: int) -> NodeTelemetry | None:
    return (db.query(NodeTelemetry).filter(NodeTelemetry.node_id == node_id)
            .order_by(NodeTelemetry.reported_at.desc(), NodeTelemetry.id.desc()).first())


def _node_out(db: Session, node: Node) -> dict:
    latest = _latest(db, node.id)
    return {
        "id": node.id, "gpu_model": node.gpu_model, "vram_gb": node.vram_gb,
        "system_ram_gb": node.system_ram_gb, "status": node.status,
        "temperature_limit_c": node.temperature_limit_c, "cuda_version": node.cuda_version,
        "driver_version": node.driver_version, "agent_api_key": node.agent_api_key,
        "last_report_at": latest.reported_at if latest else None, "latest": _sample(latest),
    }


def _timing() -> dict:
    return {"report_every_seconds": node_health.report_every(),
            "offline_after_seconds": int(node_health.offline_after().total_seconds())}


# ─────────────── worker agent (X-Agent-Key) ───────────────
@router.post("/agent/heartbeat", summary="[worker agent] Report hardware usage; returns the node's state")
def heartbeat(payload: HeartbeatIn, db: Session = Depends(get_db), node: Node = Depends(get_agent_node)):
    now = datetime.utcnow()
    db.add(NodeTelemetry(node_id=node.id, reported_at=now, **payload.model_dump(
        exclude={"cuda_version", "driver_version"})))
    if payload.cuda_version:
        node.cuda_version = payload.cuda_version
    if payload.driver_version:
        node.driver_version = payload.driver_version
    node.status = node_health.state_from_report(db, node, payload.gpu_temp_c)
    node_health.prune(db, node.id, now)
    db.commit()
    return {"node_id": node.id, "status": node.status, "temperature_limit_c": node.temperature_limit_c,
            "vram_gb": node.vram_gb, **_timing()}


@router.get("/agent/jobs/next", summary="[worker agent] Take the next job queued on this node")
def next_job(db: Session = Depends(get_db), node: Node = Depends(get_agent_node)):
    if node.status not in ("online", "busy"):          # throttled / flagged / offline nodes get no new work
        return {"job": None}
    job = (db.query(Job).join(Rental, Rental.id == Job.rental_id)
           .filter(Rental.node_id == node.id, Rental.status == "active", Job.status == "queued")
           .order_by(Job.created_at.asc(), Job.id.asc()).first())
    if job is None:
        return {"job": None}
    job.status, job.started_at = "running", datetime.utcnow()
    db.commit()
    return {"job": {
        "id": job.id, "name": job.name, "entry_command": job.entry_command, "arguments": job.arguments,
        "python_version": job.python_version, "output_dir": job.output_dir or "outputs",
        "checkpoint_dir": job.checkpoint_dir or "checkpoints",
        "has_workspace": bool(job.workspace_drive_folder),
    }}


@router.post("/agent/jobs/{job_id}/finish", summary="[worker agent] Report how a job ended")
def finish_job(job_id: int, payload: JobFinishIn, db: Session = Depends(get_db),
               node: Node = Depends(get_agent_node)):
    job = db.get(Job, job_id)
    rental = db.get(Rental, job.rental_id) if job and job.rental_id else None
    if job is None or rental is None or rental.node_id != node.id:
        raise HTTPException(status_code=404, detail="That job is not running on this node.")
    if job.status == "running":
        job.status, job.finished_at = payload.status, datetime.utcnow()
        if job.started_at:
            job.duration_seconds = int((job.finished_at - job.started_at).total_seconds())
        db.commit()
    elif job.status not in ("completed", "failed", "stopped", "interrupted"):
        raise HTTPException(status_code=409, detail=f"Job is '{job.status}', not running.")
    return {"id": job.id, "status": job.status}


# ─────────────── host views ───────────────
@router.get("/telemetry/nodes", summary="My nodes with their latest report (host)")
def my_nodes(db: Session = Depends(get_db), host: User = Depends(require_host)):
    node_health.mark_offline(db)
    nodes = (db.query(Node).filter(Node.host_id == host.id, Node.status != "removed")
             .order_by(Node.created_at.asc(), Node.id.asc()).all())
    return {**_timing(), "nodes": [_node_out(db, n) for n in nodes]}


@router.get("/telemetry/nodes/{node_id}", summary="One node: state, current values and recent history")
def node_telemetry(node_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user),
                   minutes: int = Query(default=30, ge=5, le=1440)):
    node = db.get(Node, node_id)
    if node is None or node.status == "removed" or (node.host_id != user.id and not user.is_admin):
        raise HTTPException(status_code=404, detail="Node not found.")
    node_health.mark_offline(db)
    since = datetime.utcnow() - timedelta(minutes=minutes)
    rows = (db.query(NodeTelemetry).filter(NodeTelemetry.node_id == node.id, NodeTelemetry.reported_at >= since)
            .order_by(NodeTelemetry.reported_at.asc(), NodeTelemetry.id.asc()).all())
    step = max(1, -(-len(rows) // MAX_POINTS))
    points = rows[::step]
    if rows and points[-1] is not rows[-1]:
        points.append(rows[-1])
    data = _node_out(db, node)
    if node.host_id != user.id:
        data.pop("agent_api_key")
    return {**_timing(), "node": data, "minutes": minutes, "history": [_sample(t) for t in points]}
