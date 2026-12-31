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
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import job_queue
import node_health
from billing import lock_node, settle, settle_if_due
from database import get_db
from deps import get_agent_node, get_current_user, require_host
from job_execution import CONTACT_TIMEOUT, finish, latest_report, time_left, worker_problem
from models import Job, JobLog, JobRun, Node, NodeTelemetry, Rental, User
from schemas import HeartbeatIn, JobFinishIn, LogChunk
from verification import INVENTORY_FIELDS, verify_report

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


def _node_out(db: Session, node: Node) -> dict:
    latest = latest_report(db, node.id)
    return {
        "id": node.id, "gpu_model": node.gpu_model, "vram_gb": node.vram_gb,
        "system_ram_gb": node.system_ram_gb, "status": node.status,
        "verification_status": node.verification_status,
        "temperature_limit_c": node.temperature_limit_c, "cuda_version": node.cuda_version,
        "driver_version": node.driver_version, "agent_api_key": node.agent_api_key,
        "last_report_at": latest.reported_at if latest else None, "latest": _sample(latest),
    }


def _timing() -> dict:
    return {"report_every_seconds": node_health.report_every(),
            "offline_after_seconds": int(node_health.offline_after().total_seconds())}


# ─────────────── worker agent (X-Agent-Key) ───────────────
@router.get("/agent/config", summary="[worker agent] Read the settings the host chose for this node")
def agent_config(node: Node = Depends(get_agent_node)):
    return {"node_id": node.id, "work_path": node.work_path}


@router.post("/agent/heartbeat", summary="[worker agent] Report hardware usage; returns the node's state")
def heartbeat(payload: HeartbeatIn, db: Session = Depends(get_db), node: Node = Depends(get_agent_node)):
    key = node.agent_api_key
    node = lock_node(db, node.id)
    if node.status == "removed" or node.agent_api_key != key:
        raise HTTPException(401, "Unknown or revoked agent API key.")
    now = datetime.utcnow()
    # Check the previous report before accepting a reconnect or pruning history.
    active = db.query(Rental).filter_by(node_id=node.id, status="active").with_for_update().all()
    for rental in active:
        settle_if_due(db, rental, node, now, invalid_report=payload.simulated)
    check = verify_report(db, node, payload)
    db.add(NodeTelemetry(node_id=node.id, reported_at=now, **payload.model_dump(
        exclude={"cuda_version", "driver_version"} | INVENTORY_FIELDS)))
    if payload.cuda_version:
        node.cuda_version = payload.cuda_version
    if payload.driver_version:
        node.driver_version = payload.driver_version
    node.status = node_health.state_from_report(db, node, payload.gpu_temp_c)
    node_health.prune(db, node.id, now)
    db.commit()
    return {"node_id": node.id, "status": node.status, "verification_status": check.status,
            "mismatched_fields": check.mismatched_fields, "temperature_limit_c": node.temperature_limit_c,
            "vram_gb": node.vram_gb, "work_path": node.work_path, **_timing()}


@router.get("/agent/jobs/next", summary="[worker agent] Take the next job queued on this node")
def next_job(protocol: int = 1, db: Session = Depends(get_db), node: Node = Depends(get_agent_node)):
    # Older agents cannot honor cancellation, deadlines or the selected environment.
    if protocol < 2:
        return {"job": None}
    # Serialize dispatch with reordering, pausing, finishes and settlement.
    node = lock_node(db, node.id)
    if worker_problem(db, node, datetime.utcnow(), node_health.offline_after()):
        return {"job": None}
    rental = (db.query(Rental).filter_by(node_id=node.id, status="active")
              .filter(Rental.ends_at > datetime.utcnow()).with_for_update().first())
    if not rental or db.query(JobRun).filter_by(active_node_id=node.id).with_for_update().first():
        return {"job": None}
    options = job_queue.settings(db, rental.id, lock=True)
    if options and options.paused:
        return {"job": None}
    row = job_queue.ordered(db, rental, lock=True).first()
    if not row:
        return {"job": None}
    job, _ = row
    now = datetime.utcnow()
    seconds = time_left(rental, now)
    if not seconds or (options and seconds < 60 * options.min_remaining_minutes):
        return {"job": None}
    if job.python_version not in node.python_versions or not job.workspace_drive_folder:
        run = JobRun(job_id=job.id)
        db.add(run)
        finish(job, run, "failed", now, "The workspace or requested Python version is unavailable.")
        job_queue.pause_after_failure(db, job)
        db.commit()
        return {"job": None}
    # Conditional update covers SQLite. The unique active node also protects concurrent claimers.
    if not db.query(Job).filter_by(id=job.id, status="queued").update(
            {Job.status: "running", Job.started_at: now}):
        return {"job": None}
    db.add(JobRun(job_id=job.id, active_node_id=node.id, last_contact=now))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return {"job": None}
    return {"job": {
        "id": job.id, "name": job.name, "entry_command": job.entry_command, "arguments": job.arguments,
        "python_version": job.python_version, "dependency_file": job.dependency_file,
        "output_dir": job.output_dir or "outputs", "checkpoint_dir": job.checkpoint_dir or "checkpoints",
        "has_workspace": True, "remaining_seconds": time_left(rental, datetime.utcnow()),
    }}


def _assignment(db, node, job_id):
    row = (db.query(Job, Rental, JobRun).join(Rental, Job.rental_id == Rental.id)
           .join(JobRun, JobRun.job_id == Job.id)
           .filter(Job.id == job_id, Rental.node_id == node.id).with_for_update().first())
    if not row:
        raise HTTPException(404, "Job assignment not found.")
    return row


@router.post("/agent/jobs/{job_id}/control", summary="Renew worker contact and read stop requests and extensions")
def control(job_id: int, db: Session = Depends(get_db), node: Node = Depends(get_agent_node)):
    node = lock_node(db, node.id)
    job, rental, run = _assignment(db, node, job_id)
    now = datetime.utcnow()
    if (job.status == "running" and run.active_node_id == node.id and time_left(rental, now)
            and now - run.last_contact > CONTACT_TIMEOUT):
        # A late control poll must not erase a timeout before the watcher sees it.
        settle_if_due(db, rental, node, now)
    remaining = time_left(rental, now)
    action = None
    if job.status != "running" or run.active_node_id != node.id:
        db.commit()
        return {"action": "interrupted", "remaining_seconds": 0}
    report = latest_report(db, node.id)
    if run.stop_requested:
        action = "stopped"
    elif (not remaining or node.status in ("flagged", "offline") or not report or report.simulated
          or now - report.reported_at > node_health.offline_after()):
        action = "interrupted"
    run.last_contact = now
    db.commit()
    return {"action": action, "remaining_seconds": remaining}


@router.post("/agent/jobs/{job_id}/logs", summary="Append captured job output")
def append_log(job_id: int, payload: LogChunk, db: Session = Depends(get_db),
               node: Node = Depends(get_agent_node)):
    job, _, run = _assignment(db, node, job_id)
    if job.status != "running" or run.active_node_id != node.id:
        raise HTTPException(409, "Job is already closed.")
    previous = db.get(JobLog, (job_id, payload.sequence))
    if not previous:
        db.add(JobLog(job_id=job_id, **payload.model_dump()))
        db.commit()
    elif previous.content != payload.content or previous.stream != payload.stream:
        raise HTTPException(409, "Log sequence already used.")
    return {"sequence": payload.sequence}


@router.post("/agent/jobs/{job_id}/finish", summary="Acknowledge process exit and result synchronization")
def finish_job(job_id: int, payload: JobFinishIn, db: Session = Depends(get_db),
               node: Node = Depends(get_agent_node)):
    node = lock_node(db, node.id)
    job, rental, run = _assignment(db, node, job_id)
    now = datetime.utcnow()
    if job.status == "running" and run.active_node_id == node.id:
        settle_if_due(db, rental, node, now)
        if payload.status == "interrupted" and rental.status == "active" and rental.escrow_txn_id:
            settle(db, rental, node, "interrupted", now)
    if job.status == "running":
        if payload.status == "completed" and payload.exit_code != 0:
            raise HTTPException(422, "Completion requires a successful process exit.")
        finish(job, run, payload.status, now, payload.message, payload.exit_code)
        if payload.status == "failed" and time_left(rental, now):
            job_queue.pause_after_failure(db, job)
    elif run.active_node_id == node.id:
        run.active_node_id = None
    db.commit()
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
