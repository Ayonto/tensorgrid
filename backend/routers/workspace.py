"""F3 · Secure Workspace Isolation & Host File-System Protection  (Member-2)

The isolation itself happens on the host machine (see agent/sandbox.py): each
job gets one folder, every path is checked against it, and the folder is wiped
when the job ends. This router is the platform side: the worker agent reports
each blocked access here, repeated attempts stop the job, and hosts/researchers
can review what was blocked.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from database import get_db
from deps import get_agent_node, get_current_user
from models import Job, JobRun, Node, Rental, User, WorkspaceViolation

# Same limit the sandbox enforces locally: this many blocked attempts stop a job.
MAX_VIOLATIONS = 3

router = APIRouter(tags=["F3 · Workspace Isolation"])


class ViolationReport(BaseModel):
    job_id: int | None = None
    operation: str = Field(min_length=1, max_length=30)
    attempted_path: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=200)


def _violation_out(v: WorkspaceViolation, node: Node, job: Job | None, user: User) -> dict:
    return {
        "id": v.id, "node_id": v.node_id, "node_gpu_model": node.gpu_model,
        "job_id": v.job_id, "job_name": job.name if job else None,
        "operation": v.operation, "attempted_path": v.attempted_path, "reason": v.reason,
        "job_stopped": v.job_stopped, "created_at": v.created_at,
        "as_host": node.host_id == user.id,
    }


@router.post("/agent/violations", status_code=201, summary="[worker agent] Report a blocked file access")
def report_violation(payload: ViolationReport, db: Session = Depends(get_db),
                     node: Node = Depends(get_agent_node)):
    job = None
    if payload.job_id is not None:
        job = db.get(Job, payload.job_id)
        rental = db.get(Rental, job.rental_id) if job and job.rental_id else None
        if job is None or rental is None or rental.node_id != node.id:
            raise HTTPException(status_code=404, detail="That job is not running on this node.")

    v = WorkspaceViolation(node_id=node.id, job_id=payload.job_id, operation=payload.operation,
                           attempted_path=payload.attempted_path, reason=payload.reason)
    db.add(v)
    db.flush()

    count = stop = 0
    if job is not None:
        count = db.query(WorkspaceViolation).filter(WorkspaceViolation.job_id == job.id).count()
        if count >= MAX_VIOLATIONS and job.status in ("queued", "running"):
            run = db.get(JobRun, job.id)
            if run and run.active_node_id:
                # Keep Drive writes open until the worker has synchronized its files.
                run.stop_requested = True
            else:
                job.status, job.finished_at = "stopped", datetime.utcnow()
            v.job_stopped = stop = True
    db.commit()
    return {"id": v.id, "violation_count": count, "max_violations": MAX_VIOLATIONS,
            "stop_job": bool(stop or (job is not None and job.status == "stopped"))}


@router.get("/workspace/violations", summary="Blocked accesses on my nodes or by my jobs")
def list_violations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    node_id: int | None = Query(default=None),
    job_id: int | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
):
    # Only rows the caller owns: their node (host view) or their job (researcher view).
    query = (
        db.query(WorkspaceViolation, Node, Job)
        .join(Node, Node.id == WorkspaceViolation.node_id)
        .outerjoin(Job, Job.id == WorkspaceViolation.job_id)
        .filter(or_(Node.host_id == user.id, Job.user_id == user.id))
    )
    if node_id is not None:
        query = query.filter(WorkspaceViolation.node_id == node_id)
    if job_id is not None:
        query = query.filter(WorkspaceViolation.job_id == job_id)
    rows = query.order_by(WorkspaceViolation.created_at.desc(), WorkspaceViolation.id.desc()).limit(limit).all()
    return {"max_violations": MAX_VIOLATIONS,
            "items": [_violation_out(v, n, j, user) for v, n, j in rows]}
