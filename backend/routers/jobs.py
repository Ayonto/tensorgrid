"""F8 · Job Submission & Training Execution  (Member-1)

A job is a 'run spec' that executes inside an already-active rental.
This feature never rents or charges the wallet — it only declares and runs.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import ValidationError
from sqlalchemy import and_
from sqlalchemy.orm import Session

import drive
import node_health
import training_studio
from database import get_db
from deps import get_current_user
from job_execution import time_left, validate_spec, worker_problem
from models import JobOutput, JobRecovery, Job, JobLog, JobRun, Node, Rental, User, Workspace
from routers.drive_workspaces import _drive_errors, _require_connection
from schemas import JobCreate, JobOut

router = APIRouter(prefix="/jobs", tags=["F8 · Job Submission"])


def require_researcher(user: User = Depends(get_current_user)):
    if not user.is_researcher:
        raise HTTPException(403, "Researcher capability required.")
    return user


def _details(db, user_id):
    return (db.query(Job, JobRun, Node.gpu_model, Workspace.id)
            .outerjoin(JobRun, JobRun.job_id == Job.id)
            .outerjoin(Rental, Rental.id == Job.rental_id)
            .outerjoin(Node, Node.id == Rental.node_id)
            .outerjoin(Workspace, and_(Workspace.user_id == Job.user_id,
                                      Workspace.drive_folder_id == Job.workspace_drive_folder))
            .filter(Job.user_id == user_id))


def _serialize(job, run, gpu, workspace_id):
    return {
        "id": job.id,
        "stop_requested": bool(run and run.stop_requested),
        "message": run.message if run else None,
        "exit_code": run.exit_code if run else None,
        "workspace_id": workspace_id,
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
    user: User = Depends(require_researcher),
    status_filter: str | None = Query(default=None, alias="status",
                                       description="running|completed|interrupted|failed|stopped|draft|queued"),
):
    query = _details(db, user.id)
    if status_filter:
        query = query.filter(Job.status == status_filter)
    jobs = query.order_by(Job.created_at.desc(), Job.id.desc()).all()
    return [_serialize(*row) for row in jobs]


@router.get("/rentals", summary="My active, unexpired rentals and their worker availability")
def job_rentals(db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    now = datetime.utcnow()
    rows = (db.query(Rental, Node).join(Node, Rental.node_id == Node.id)
            .filter(Rental.renter_id == user.id, Rental.status == "active", Rental.ends_at > now)
            .order_by(Rental.ends_at).all())
    return {"server_time": now, "rentals": [
        {"id": rental.id, "node_id": node.id, "gpu_model": node.gpu_model, "host_name": node.host.full_name,
         "python_versions": node.python_versions, "locked_rate": float(rental.locked_rate),
         "ends_at": rental.ends_at, "problem": worker_problem(db, node, now, node_health.offline_after())}
        for rental, node in rows]}


def _validate(db, user, spec):
    rental = db.get(Rental, spec.rental_id)
    if not rental or rental.renter_id != user.id:
        raise HTTPException(404, "Rental not found.")
    if not time_left(rental, datetime.utcnow()):
        raise HTTPException(409, "Choose an active rental with time remaining.")
    workspace = db.query(Workspace).filter_by(user_id=user.id, drive_folder_id=spec.workspace_drive_folder).first()
    if not workspace:
        raise HTTPException(404, "Workspace not found.")
    conn = _require_connection(db, user)
    with _drive_errors(db, conn):
        files, truncated = drive.Drive(conn).walk(workspace.drive_folder_id)
    if truncated:
        raise HTTPException(422, "Drive could not list the entire project. Choose a smaller workspace.")
    validate_spec(spec, files)
    # A Drive listing can outlast the rental. Re-read under lock before accepting.
    db.refresh(rental, with_for_update=True)
    node = db.get(Node, rental.node_id)
    if not node or spec.python_version not in node.python_versions:
        raise HTTPException(422, "Select a Python version offered by this node.")
    if not spec.as_draft:
        problem = worker_problem(db, node, datetime.utcnow(), node_health.offline_after())
        if problem:
            raise HTTPException(409, problem)
    if not time_left(rental, datetime.utcnow()):
        raise HTTPException(409, "This rental has ended.")


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED, summary="Save or queue a run")
def create_job(payload: JobCreate, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    _validate(db, user, payload)
    job = Job(**payload.model_dump(exclude={"as_draft"}), user_id=user.id,
              status="draft" if payload.as_draft else "queued")
    db.add(job)
    db.commit()
    return get_job(job.id, db, user)


def _owned(db, user, job_id, *, lock=False):
    query = db.query(Job).filter_by(id=job_id, user_id=user.id)
    job = (query.with_for_update() if lock else query).first()
    if job is None:
        raise HTTPException(404, "Job not found.")
    return job


@router.get("/{job_id}", response_model=JobOut, summary="Job detail")
def get_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    row = _details(db, user.id).filter(Job.id == job_id).first()
    if not row:
        raise HTTPException(404, "Job not found.")
    return _serialize(*row)


@router.get("/{job_id}/studio", tags=["F9 · Training Studio"], summary="Rental, telemetry and saved files for my job")
def studio(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    return training_studio.snapshot(db, get_job(job_id, db, user))


@router.get("/{job_id}/logs", summary="Read captured process output in order")
def job_logs(job_id: int, after: int = Query(default=0, ge=0), db: Session = Depends(get_db),
             user: User = Depends(require_researcher)):
    _owned(db, user, job_id)
    rows = (db.query(JobLog).filter(JobLog.job_id == job_id, JobLog.sequence > after)
            .order_by(JobLog.sequence).limit(101).all())
    return {"chunks": [{"sequence": row.sequence, "stream": row.stream, "content": row.content,
                        "created_at": row.created_at}
                       for row in rows[:100]], "more": len(rows) > 100}


@router.post("/{job_id}/launch", response_model=JobOut, summary="Validate and queue a saved draft")
def launch_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    job = _owned(db, user, job_id)
    if job.status == "queued":
        return get_job(job.id, db, user)
    if job.status != "draft":
        raise HTTPException(409, "Only a draft can be launched.")
    try:
        spec = JobCreate.model_validate(job)
    except ValidationError:
        raise HTTPException(422, "This older draft is incomplete. Create a new job with a workspace and Python version.")
    _validate(db, user, spec)
    changed = db.query(Job).filter_by(id=job_id, status="draft").update(
        {Job.status: "queued", Job.output_dir: spec.output_dir, Job.checkpoint_dir: spec.checkpoint_dir,
         Job.dependency_file: spec.dependency_file})
    if not changed:
        raise HTTPException(409, "The draft has already been launched or removed.")
    db.commit()
    return get_job(job.id, db, user)


@router.post("/{job_id}/stop", response_model=JobOut, summary="Cancel a queued job or request worker shutdown")
def stop_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    job = _owned(db, user, job_id, lock=True)
    if job.status == "queued":
        changed = db.query(Job).filter_by(id=job_id, status="queued").update(
            {Job.status: "stopped", Job.finished_at: datetime.utcnow()})
        if not changed:
            db.refresh(job)
    if job.status == "running":
        run = db.get(JobRun, job_id, with_for_update=True)
        if not run or run.active_node_id is None:
            raise HTTPException(409, "This job has no connected execution worker.")
        run.stop_requested = True
    elif job.status != "stopped":
        raise HTTPException(409, "Only queued or running jobs can be stopped.")
    db.commit()
    return get_job(job.id, db, user)


@router.delete("/{job_id}", summary="Delete an unclaimed job")
def delete_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    _owned(db, user, job_id, lock=True)
    if not db.query(Job).filter(Job.id == job_id, Job.status.in_(("draft", "queued"))).delete():
        raise HTTPException(409, "Only draft or queued jobs can be deleted.")
    db.commit()
    return {"deleted": True, "id": job_id}


def _checkpoint(db, user, job):
    if job.status != "interrupted":
        raise HTTPException(409, "Only interrupted jobs can be recovered.")
    outputs = (db.query(JobOutput).filter_by(job_id=job.id, kind="checkpoint")
               .filter(JobOutput.size_bytes > 0)
               .order_by(JobOutput.created_at.desc(), JobOutput.id.desc()).all())
    if not outputs:
        return None
    conn = _require_connection(db, user)
    with _drive_errors(db, conn):
        client = drive.Drive(conn)
        for output in outputs:
            try:
                meta = client.get(output.drive_file_id, "id,trashed,size")
            except drive.DriveError as exc:
                if exc.status == 404:
                    continue
                raise
            if not meta.get("trashed") and int(meta.get("size") or 0) == output.size_bytes:
                return output


@router.get("/{job_id}/recovery")
def recovery(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    job = _owned(db, user, job_id)
    record = db.get(JobRecovery, job.id)
    if record:
        child = _owned(db, user, record.replacement_id)
        return {"replacement_id": child.id, "status": child.status}
    output = _checkpoint(db, user, job)
    if not output:
        return {"checkpoint": None}
    original = db.get(Rental, job.rental_id)
    options = [r for r in job_rentals(db, user)["rentals"]
               if r["node_id"] != original.node_id and not r["problem"]
               and job.python_version in r["python_versions"]]
    return {"checkpoint": output.path, "checkpoint_id": output.id, "rentals": options}


@router.post("/{job_id}/resume", response_model=JobOut, status_code=201)
def resume(job_id: int, rental_id: int, checkpoint_id: int, db: Session = Depends(get_db),
           user: User = Depends(require_researcher)):
    source = _owned(db, user, job_id)
    output = _checkpoint(db, user, source)
    if not output or output.id != checkpoint_id:
        raise HTTPException(409, "Checkpoint changed or unavailable. Refresh recovery options.")
    fields = {k: getattr(source, k) for k in JobCreate.model_fields if k not in ("rental_id", "as_draft")}
    spec = JobCreate(rental_id=rental_id, **fields)
    _validate(db, user, spec)
    if db.get(Rental, rental_id).node_id == db.get(Rental, source.rental_id).node_id:
        raise HTTPException(409, "Choose a different node.")
    _owned(db, user, job_id, lock=True)
    if db.query(JobRecovery).filter_by(source_id=job_id).with_for_update().first():
        raise HTTPException(409, "A replacement job already exists.")
    child = Job(**spec.model_dump(exclude={"as_draft"}), user_id=user.id, status="queued")
    db.add(child)
    db.flush()
    db.add(JobRecovery(source_id=job_id, checkpoint_id=output.id, replacement_id=child.id))
    db.commit()
    return get_job(child.id, db, user)
