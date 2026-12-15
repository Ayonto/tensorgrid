"""F9 · Read-only job studio. Rental settlement belongs to F7/F11, uploads to F6."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from models import JobOutput, NodeTelemetry, Rental
from node_health import offline_after
from routers.telemetry import _sample


def _billing(db, rental, until):
    """Use F11's settled value, or estimate full rental minutes confirmed by F5."""
    if rental.status in ("completed", "cancelled"):
        return {"settled": True, "amount": rental.actual_cost, "minutes": rental.used_minutes}
    if not rental.started_at or rental.status != "active":
        return None
    # A missed heartbeat must not cause an ever-increasing cost in the studio.
    last = (db.query(NodeTelemetry.reported_at)
            .filter(NodeTelemetry.node_id == rental.node_id, NodeTelemetry.simulated.is_(False),
                    NodeTelemetry.reported_at.between(rental.started_at, until))
            .order_by(NodeTelemetry.reported_at.desc()).first())
    if not last:
        return None
    minutes = min(rental.hours * 60, int((last.reported_at - rental.started_at).total_seconds() // 60))
    amount = (rental.locked_rate * minutes / 60).quantize(Decimal("0.01"))
    return {"settled": False, "amount": min(amount, rental.max_cost), "minutes": minutes,
            "through": last.reported_at}


def snapshot(db: Session, job: dict) -> dict:
    now = datetime.utcnow()
    files = (db.query(JobOutput).filter_by(job_id=job["id"])
             .order_by(JobOutput.kind.desc(), JobOutput.path, JobOutput.id).all())
    data = {
        "server_time": now, "job": job, "rental": None, "telemetry": None,
        "offline_after_seconds": offline_after().total_seconds(),
        "files": [{"id": f.id, "path": f.path, "kind": f.kind, "size_bytes": f.size_bytes,
                   "drive_link": f.drive_link, "created_at": f.created_at} for f in files],
    }
    if not job["rental_id"] or job["status"] == "draft":
        return data
    rental = db.get(Rental, job["rental_id"])
    if not rental or rental.renter_id != job["user_id"]:
        return data
    until = min(now, job["finished_at"] or now, rental.ends_at or now)
    data["rental"] = {
        "id": rental.id, "hours": rental.hours, "locked_rate": rental.locked_rate,
        "max_cost": rental.max_cost, "status": rental.status, "ends_at": rental.ends_at,
        "billing": _billing(db, rental, until),
    }
    # A node can have other renters. Never show their samples, host keys or idle time.
    if job["started_at"]:
        start = max(job["started_at"], rental.started_at or job["started_at"])
        report = (db.query(NodeTelemetry)
                  .filter(NodeTelemetry.node_id == rental.node_id,
                          NodeTelemetry.reported_at.between(start, until))
                  .order_by(NodeTelemetry.reported_at.desc(), NodeTelemetry.id.desc()).first())
        data["telemetry"] = _sample(report)
    return data
