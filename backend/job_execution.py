"""F8 run validation and lifecycle shared by the researcher and worker routes."""
from datetime import datetime, timedelta
import re
import shlex

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import Job, JobRun, NodeTelemetry, Rental

# Independent of node heartbeats. A worker can die while its telemetry stays online.
CONTACT_TIMEOUT = timedelta(seconds=45)


def relative_path(raw: str) -> str:
    path = raw.replace("\\", "/").removeprefix("./").rstrip("/")
    parts = path.split("/")
    for part in parts:
        if (not part or part in (".", "..") or part.endswith((" ", "."))
                or re.search(r'[\x00-\x1f<>:"|?*]', part)
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", part)):
            raise HTTPException(422, "Use relative workspace paths without parent or reserved components.")
    if parts[0].casefold() in (".tmp", ".venv"):
        raise HTTPException(422, "The .tmp and .venv folders are reserved for the worker.")
    return path


def validate_spec(spec, files: list[dict]):
    try:
        command = shlex.split(spec.entry_command)
        args = shlex.split(spec.arguments or "")
    except ValueError:
        raise HTTPException(422, "Check the quotes in the entry command and arguments.")
    if any("\0" in token for token in command + args):
        raise HTTPException(422, "Command and arguments cannot contain null bytes.")
    if command and re.fullmatch(r"python(?:3(?:\.\d+)?)?(?:\.exe)?", command[0], re.I):
        interpreter = command.pop(0).lower().removesuffix(".exe")
        if interpreter not in ("python", "python3", "python" + spec.python_version):
            raise HTTPException(422, "The entry command and selected Python version disagree.")
    if not command or not command[0].lower().endswith(".py"):
        raise HTTPException(422, "Enter a Python script, for example python train.py.")
    script = relative_path(command[0])
    paths = set()
    names = set()
    for item in files:
        if not item["copyable"]:
            continue
        path = relative_path(item["path"])
        if path.casefold() in names or path != item["path"]:
            raise HTTPException(422, "Remove duplicate or ambiguous file paths from the Drive folder.")
        names.add(path.casefold())
        paths.add(path)
    if script not in paths:
        raise HTTPException(422, "The entry script is missing from the selected Drive workspace.")
    if spec.dependency_file:
        spec.dependency_file = relative_path(spec.dependency_file)
        if spec.dependency_file not in paths:
            raise HTTPException(422, "The dependency file is missing from the selected Drive workspace.")
    spec.output_dir = relative_path(spec.output_dir)
    spec.checkpoint_dir = relative_path(spec.checkpoint_dir)
    output = spec.output_dir.casefold() + "/"
    checkpoint = spec.checkpoint_dir.casefold() + "/"
    if output.startswith(checkpoint) or checkpoint.startswith(output):
        raise HTTPException(422, "Choose separate, non-overlapping output and checkpoint folders.")
    if any(output.startswith(name + "/") or checkpoint.startswith(name + "/") for name in names):
        raise HTTPException(422, "An output or checkpoint folder conflicts with an existing file.")


def time_left(rental, now):
    if rental.status != "active" or not rental.ends_at:
        return 0
    return max(0, (rental.ends_at - now).total_seconds())


def latest_report(db, node_id):
    return (db.query(NodeTelemetry).filter(NodeTelemetry.node_id == node_id)
            .order_by(NodeTelemetry.reported_at.desc(), NodeTelemetry.id.desc()).first())


def worker_problem(db, node, now, max_age):
    if not node or node.status not in ("busy", "online"):
        return "The rented node is currently unavailable."
    report = latest_report(db, node.id)
    if not report or now - report.reported_at > max_age:
        return "Waiting for a recent worker report."
    if report.simulated:
        return "A live GPU report is required to run a job."
    return None


def finish(job, run, status, when, message=None, exit_code=None):
    job.status = status
    job.finished_at = when
    if job.started_at:
        job.duration_seconds = max(0, int((when - job.started_at).total_seconds()))
    if run:
        run.active_node_id = None
        run.exit_code = exit_code
        run.message = message
        run.stop_requested = False


def expire_jobs(db: Session, now: datetime):
    """Expire unclaimed jobs and abandon only runs whose control channel died."""
    from billing import lock_rental, settle_if_due
    from job_queue import close_waiting
    # Catch legacy rentals and downtime. Recheck after locking in case of an extension.
    expired = (db.query(Rental.id).join(Job, Job.rental_id == Rental.id)
               .filter(Job.status == "queued", or_(Rental.status != "active", Rental.ends_at.is_(None),
                                                  Rental.ends_at <= now)).distinct().all())
    for (rental_id,) in expired:
        rental, _ = lock_rental(db, rental_id)
        if not time_left(rental, now):
            close_waiting(db, rental, min(now, rental.ends_at or now))
        db.commit()
    stale = (db.query(Job.id, Job.rental_id).join(JobRun, JobRun.job_id == Job.id)
             .filter(JobRun.active_node_id.isnot(None), JobRun.last_contact < now - CONTACT_TIMEOUT).all())
    for job_id, rental_id in stale:
        # Recheck in billing lock order before releasing the worker's assignment.
        if rental_id:
            rental, node = lock_rental(db, rental_id)
            settle_if_due(db, rental, node, now)
        job = db.get(Job, job_id, with_for_update=True, populate_existing=True)
        run = db.get(JobRun, job_id, with_for_update=True, populate_existing=True)
        if not run or not run.active_node_id or run.last_contact >= now - CONTACT_TIMEOUT:
            db.commit()
            continue
        if job.status == "running":
            finish(job, run, "interrupted", run.last_contact, "Worker contact lost during execution or sync.")
        else:
            run.active_node_id = None
        db.commit()


def interrupt_rental(db, rental_id, cutoff):
    jobs = (db.query(Job).filter(Job.rental_id == rental_id, Job.status.in_(("queued", "running")))
            .with_for_update().all())
    for job in jobs:
        run = db.query(JobRun).filter_by(job_id=job.id).with_for_update().first()
        finish(job, run, "interrupted", max(cutoff, job.started_at or job.created_at),
               "Host reports stopped. Billing ended at the last valid report.")
