"""F8 · Job Submission & Training Execution  (Member-1)

A job is a 'run spec' that executes inside an already-active rental.
This feature never rents or charges the wallet — it only declares and runs.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models import Job, Node, Rental, User
from schemas import JobCreate, JobOut

router = APIRouter(prefix="/jobs", tags=["F8 · Job Submission"])


def _serialize(job: Job, db: Session) -> dict:
    gpu = None
    if job.rental_id:
        rental = db.get(Rental, job.rental_id)
        if rental:
            node = db.get(Node, rental.node_id)
            gpu = node.gpu_model if node else None
    return {
        "id": job.id,
        "rental_id": job.rental_id,
        "user_id": job.user_id,
        "name": job.name,
        "node_gpu_model": gpu,
        "workspace_drive_folder": job.workspace_drive_folder,
        "entry_command": job.entry_command,
        "arguments": job.arguments,
        "python_version": job.python_version,
        "dependency_file": job.dependency_file,
        "output_dir": job.output_dir,
        "checkpoint_dir": job.checkpoint_dir,
        "status": job.status,
        "billed_cost": float(job.billed_cost or 0),
        "duration_seconds": job.duration_seconds or 0,
        "created_at": job.created_at,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
    }


@router.get("", response_model=list[JobOut], summary="My Jobs (list)")
def list_jobs(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    status_filter: str | None = Query(default=None, alias="status",
                                       description="running|completed|interrupted|failed|draft|queued"),
):
    query = db.query(Job).filter(Job.user_id == user.id)
    if status_filter:
        query = query.filter(Job.status == status_filter)
    jobs = query.order_by(Job.created_at.desc()).all()
    return [_serialize(j, db) for j in jobs]


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED,
             summary="Create a job (the run spec) inside a rental")
def create_job(payload: JobCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rental = db.get(Rental, payload.rental_id)
    if rental is None:
        raise HTTPException(status_code=404, detail="Rental not found.")
    if rental.renter_id != user.id:
        raise HTTPException(status_code=403, detail="That rental is not yours.")
    if rental.status != "active":
        raise HTTPException(status_code=409, detail="Rental must be active to run a job.")

    node = db.get(Node, rental.node_id)
    if payload.python_version and node and node.python_versions \
            and payload.python_version not in node.python_versions:
        raise HTTPException(
            status_code=422,
            detail=f"Python {payload.python_version} is not offered by this node "
                   f"(offered: {', '.join(node.python_versions)}).",
        )

    job = Job(
        rental_id=rental.id,
        user_id=user.id,
        name=payload.name,
        workspace_drive_folder=payload.workspace_drive_folder,
        entry_command=payload.entry_command,
        arguments=payload.arguments,
        python_version=payload.python_version,
        dependency_file=payload.dependency_file,
        output_dir=payload.output_dir,
        checkpoint_dir=payload.checkpoint_dir,
        status="draft" if payload.as_draft else "queued",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return _serialize(job, db)


@router.get("/{job_id}", response_model=JobOut, summary="Job detail")
def get_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.get(Job, job_id)
    if job is None or job.user_id != user.id:
        raise HTTPException(status_code=404, detail="Job not found.")
    return _serialize(job, db)


@router.post("/{job_id}/launch", response_model=JobOut, summary="Review & launch → start running")
def launch_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.get(Job, job_id)
    if job is None or job.user_id != user.id:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.status not in ("draft", "queued"):
        raise HTTPException(status_code=409, detail=f"Cannot launch a job that is '{job.status}'.")
    job.status = "running"
    job.started_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return _serialize(job, db)


@router.post("/{job_id}/stop", response_model=JobOut, summary="Stop a running job")
def stop_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user),
             outcome: str = Query(default="completed", description="completed|interrupted|failed")):
    job = db.get(Job, job_id)
    if job is None or job.user_id != user.id:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.status != "running":
        raise HTTPException(status_code=409, detail="Only a running job can be stopped.")
    if outcome not in ("completed", "interrupted", "failed"):
        raise HTTPException(status_code=422, detail="outcome must be completed|interrupted|failed.")
    job.finished_at = datetime.utcnow()
    if job.started_at:
        job.duration_seconds = int((job.finished_at - job.started_at).total_seconds())
    rental = db.get(Rental, job.rental_id) if job.rental_id else None
    if rental:
        job.billed_cost = round(float(rental.locked_rate) * job.duration_seconds / 3600, 2)
    job.status = outcome
    db.commit()
    db.refresh(job)
    return _serialize(job, db)


@router.delete("/{job_id}", summary="Delete a draft job")
def delete_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.get(Job, job_id)
    if job is None or job.user_id != user.id:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.status not in ("draft", "queued"):
        raise HTTPException(status_code=409, detail="Only draft/queued jobs can be deleted.")
    db.delete(job)
    db.commit()
    return {"deleted": True, "id": job_id}
