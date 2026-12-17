"""F5 · Node state from worker-agent reports  (Member-2)

A node's state follows its agent:
  * no report for AGENT_MISSED_REPORTS x AGENT_REPORT_SECONDS  -> offline
  * GPU temperature at or above the host's limit                -> throttled
  * an active rental on the node                                -> busy
  * otherwise                                                   -> online
"flagged" (admin) and "removed" (host) are set by people and never changed here.

`lifespan` runs the offline check in the background while the API is up, so a
node whose agent stops is marked offline even if nobody is looking at it.
"""
import threading
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

import config
from billing import lock_node, lock_rental, report_timeout, settle_if_due
from job_execution import expire_jobs
from models import Node, NodeTelemetry, Rental

AGENT_STATES = ("online", "busy", "throttled", "offline")   # the states reports may change
KEEP_HOURS = 24


def report_every() -> int:
    return config.AGENT_REPORT_SECONDS


def offline_after() -> timedelta:
    return report_timeout()


def state_from_report(db: Session, node: Node, gpu_temp_c: float) -> str:
    """The state a node is in right after a fresh report."""
    if node.status not in AGENT_STATES:
        return node.status
    if node.temperature_limit_c and gpu_temp_c >= node.temperature_limit_c:
        return "throttled"
    active = db.query(Rental.id).filter_by(node_id=node.id, status="active").with_for_update().first()
    return "busy" if active else "online"


def last_reports(db: Session, node_ids: list[int]) -> dict[int, datetime]:
    if not node_ids:
        return {}
    rows = (db.query(NodeTelemetry.node_id, func.max(NodeTelemetry.reported_at))
            .filter(NodeTelemetry.node_id.in_(node_ids)).group_by(NodeTelemetry.node_id).all())
    return dict(rows)


def mark_offline(db: Session, now: datetime | None = None) -> list[int]:
    """Nodes whose agent has missed too many reports go offline. Returns their ids."""
    now = now or datetime.utcnow()
    nodes = db.query(Node).filter(Node.status.in_(("online", "busy", "throttled"))).all()
    last = last_reports(db, [n.id for n in nodes])
    candidates = [n.id for n in nodes if last.get(n.id) is None or now - last[n.id] > offline_after()]
    gone = []
    for node_id in candidates:
        node = lock_node(db, node_id)
        report = (db.query(NodeTelemetry.reported_at).filter_by(node_id=node_id)
                  .order_by(NodeTelemetry.reported_at.desc()).with_for_update().first())
        if node.status in ("online", "busy", "throttled") and (not report or now - report[0] > offline_after()):
            node.status = "offline"
            gone.append(node.id)
        db.commit()
    settle_rentals(db, now)
    return gone


def settle_rentals(db, now):
    # Run even if nobody has the UI open. Recover missed expirations after restart.
    ids = db.query(Rental.id).filter(Rental.status == "active", Rental.escrow_txn_id.isnot(None)).all()
    for (rental_id,) in ids:
        try:
            rental, node = lock_rental(db, rental_id)
            settle_if_due(db, rental, node, now)
            db.commit()
        except Exception:
            db.rollback()
            logging.exception("Failed to settle rental %s. Will retry on next pass.", rental_id)


def prune(db: Session, node_id: int, now: datetime | None = None) -> None:
    cutoff = (now or datetime.utcnow()) - timedelta(hours=KEEP_HOURS)
    db.query(NodeTelemetry).filter(NodeTelemetry.node_id == node_id,
                                   NodeTelemetry.reported_at < cutoff).delete(synchronize_session=False)


def _watch(stop: threading.Event) -> None:
    from database import SessionLocal     # imported here so tests can swap the database first

    while not stop.wait(report_every()):
        db = SessionLocal()
        try:
            mark_offline(db)
            expire_jobs(db, datetime.utcnow())
        except Exception as e:  # noqa: BLE001 — a DB hiccup must not kill the watcher
            print(f"[node health] check failed: {e}")
            db.rollback()
        finally:
            db.close()


@asynccontextmanager
async def lifespan(app):
    stop = threading.Event()
    threading.Thread(target=_watch, args=(stop,), daemon=True, name="node-health").start()
    yield
    stop.set()
