"""Money and rental lifecycle. Callers commit once, after all ledger entries are flushed."""
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, lazyload

import config
from job_queue import close_waiting
from models import BillingRequest, Job, JobRun, Node, NodeTelemetry, NodeVerification, Rental, Transaction, User, Wallet

CENT = Decimal("0.01")
MAX_MONEY = Decimal("9999999999.99")


def begin_write(db: Session):
    # SQLite ignores FOR UPDATE. Take its writer lock before reading mutable values.
    if db.get_bind().dialect.name == "sqlite":
        connection = db.connection()
        if not connection.connection.driver_connection.in_transaction:
            connection.exec_driver_sql("BEGIN IMMEDIATE")


def claim_request(db, user_id, request_id):
    if not request_id:
        return
    db.add(BillingRequest(user_id=user_id, request_id=request_id))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Request already processed. Refresh to see the current balance.")


def get_or_create_wallet(db: Session, user_id: int, *, lock=False) -> Wallet:
    if not lock:
        wallet = db.query(Wallet).filter_by(user_id=user_id).first()
        if wallet:
            return wallet
    begin_write(db)
    # Also serialize first access when a legacy user has no wallet yet.
    db.query(User.id).filter_by(id=user_id).with_for_update().one()
    wallet = db.query(Wallet).filter_by(user_id=user_id).populate_existing().with_for_update().first()
    if wallet is None:
        wallet = Wallet(user_id=user_id, balance=Decimal(0), reserved=Decimal(0), currency="BDT")
        db.add(wallet)
        db.flush()
    return wallet


def record_txn(db, wallet, *, type, amount, status="settled", reference=None,
               rental_id=None, gateway_ref=None):
    if not 0 <= wallet.balance <= MAX_MONEY or not 0 <= wallet.reserved <= MAX_MONEY:
        raise HTTPException(409, "Wallet totals are out of range. No funds were moved.")
    txn = Transaction(wallet_id=wallet.id, user_id=wallet.user_id, type=type,
                      amount=amount, balance_after=wallet.balance, status=status,
                      reference=reference, rental_id=rental_id, gateway_ref=gateway_ref)
    db.add(txn)
    db.flush()
    return txn


def reserve_escrow(db, wallet, amount, *, reference, rental_id):
    if amount <= 0 or wallet.balance < amount:
        raise HTTPException(402, f"Insufficient balance. Need ৳{amount:.2f}, available ৳{wallet.balance:.2f}.")
    wallet.balance -= amount
    wallet.reserved += amount
    return record_txn(db, wallet, type="escrow", amount=-amount, status="held",
                      reference=reference, rental_id=rental_id)


def lock_node(db, node_id):
    begin_write(db)
    node = db.get(Node, node_id, with_for_update=True, populate_existing=True,
                  options=[lazyload(Node.verification)])
    if not node:
        raise HTTPException(404, "Node not found.")
    # A regular SELECT can see an old snapshot after waiting for a concurrent edit.
    node.verification = (db.query(NodeVerification).filter_by(node_id=node_id, current=True)
                         .populate_existing().with_for_update().one_or_none())
    return node


def lock_rental(db, rental_id):
    # Every path takes locks in the same order: node, rental, then wallets by user ID.
    begin_write(db)
    node_id = db.query(Rental.node_id).filter_by(id=rental_id).scalar()
    if node_id is None:
        raise HTTPException(404, "Rental not found.")
    node = lock_node(db, node_id)
    return db.get(Rental, rental_id, with_for_update=True, populate_existing=True), node


def report_timeout():
    return timedelta(seconds=config.AGENT_REPORT_SECONDS * config.AGENT_MISSED_REPORTS)


def _listed(node):
    return (node.status == "online" and node.accept_new_rentals and node.hourly_rate > 0
            and node.verification_status == "verified")


def _live(report, now):
    return report is not None and not report.simulated and now - report_timeout() <= report.reported_at <= now


def available_node_ids(db, nodes):
    """Batch the listing preview. Booking and approval recheck under the node lock."""
    candidates = [node.id for node in nodes if _listed(node)]
    if not candidates:
        return set()
    now = datetime.utcnow()
    reports = (db.query(NodeTelemetry.node_id, NodeTelemetry.reported_at, NodeTelemetry.simulated)
               .filter(NodeTelemetry.node_id.in_(candidates), NodeTelemetry.reported_at >= now - report_timeout())
               .order_by(NodeTelemetry.reported_at.desc(), NodeTelemetry.id.desc()))
    latest = {}
    for report in reports:
        latest.setdefault(report.node_id, report)
    busy = db.query(Rental.node_id).filter(Rental.node_id.in_(candidates), Rental.status == "active")
    return {nid for nid, report in latest.items() if _live(report, now)} - {nid for (nid,) in busy}


def require_available(db, node, now):
    if node.verification_status != "verified":
        raise HTTPException(409, "A verified hardware listing is required before renting this node.")
    if not _listed(node):
        raise HTTPException(409, "Node is unavailable for rental.")
    if db.query(Rental.id).filter_by(node_id=node.id, status="active").with_for_update().first():
        raise HTTPException(409, "Node is already rented.")
    latest = (db.query(NodeTelemetry).filter_by(node_id=node.id)
              .order_by(NodeTelemetry.reported_at.desc(), NodeTelemetry.id.desc()).with_for_update().first())
    if not _live(latest, now):
        raise HTTPException(409, "A recent live GPU report is required before renting this node.")


def last_valid(db, rental, until, *, lock=False):
    if not rental.started_at:
        return None
    query = (db.query(NodeTelemetry.reported_at)
             .filter(NodeTelemetry.node_id == rental.node_id, NodeTelemetry.simulated.is_(False),
                     NodeTelemetry.reported_at.between(rental.started_at, until))
             .order_by(NodeTelemetry.reported_at.desc()))
    if lock:
        query = query.with_for_update()
    row = query.first()
    return row[0] if row else None


def compute_cost(rental, through):
    # Count full minutes, then round once to poisha. Never round up a partial minute.
    minutes = 0
    if through and rental.started_at:
        minutes = max(0, min(rental.hours * 60, int((through - rental.started_at).total_seconds() // 60)))
    return minutes, min(rental.max_cost, (rental.locked_rate * minutes / 60).quantize(CENT))


def verify_hold(db, rental, wallet):
    # Never use a different rental's funds to cover missing escrow.
    holds = (db.query(Transaction).filter_by(wallet_id=wallet.id, rental_id=rental.id,
                                             type="escrow", status="held").with_for_update().all())
    if (not any(t.id == rental.escrow_txn_id for t in holds)
            or -sum(t.amount for t in holds) != rental.max_cost or wallet.reserved < rental.max_cost):
        raise HTTPException(409, "The rental's escrow is inconsistent. No funds were moved.")


def _lost_contact(db, rental, node, now):
    # A healthy telemetry process does not imply that the training worker is alive.
    from job_execution import CONTACT_TIMEOUT
    end = min(now, rental.ends_at or now)
    row = (db.query(JobRun.last_contact).join(Job, Job.id == JobRun.job_id)
           .filter(JobRun.active_node_id == node.id, Job.rental_id == rental.id,
                   Job.status == "running", JobRun.last_contact < end - CONTACT_TIMEOUT)
           .with_for_update().first())
    return row[0] if row else None


def settle(db, rental, node, reason, now):
    """Requires locked rental and node. Pending requests get their entire hold back."""
    if rental.status not in ("requested", "active"):
        raise HTTPException(409, "This rental has already ended.")
    active = rental.status == "active"
    minutes, charge = 0, Decimal(0)
    if active:
        end = min(now, rental.ends_at or now)
        lost = _lost_contact(db, rental, node, now)
        through = last_valid(db, rental, lost or end, lock=True)
        # A manual completion or cancellation can race the offline sweep.
        last_seen = through or rental.started_at
        if lost or not last_seen or end - last_seen > report_timeout():
            reason = "interrupted"
        # Normal expiry with continuous service gets the full booked duration.
        # For any early termination the cutoff is always the last real report.
        elif rental.ends_at and now >= rental.ends_at:
            if through and end - through <= report_timeout():
                through, reason = end, "completed"
            else:
                reason = "interrupted"
        minutes, charge = compute_cost(rental, through)

    ids = {rental.renter_id, node.host_id} if charge else {rental.renter_id}
    wallets = {uid: get_or_create_wallet(db, uid, lock=True) for uid in sorted(ids)}
    renter = wallets[rental.renter_id]
    verify_hold(db, rental, renter)
    refund = rental.max_cost - charge
    renter.reserved -= rental.max_cost
    if charge:
        record_txn(db, renter, type="charge", amount=-charge, rental_id=rental.id,
                   reference=f"Rental #{rental.id} · {minutes} min from escrow")
        host = wallets[node.host_id]
        host.balance += charge
        record_txn(db, host, type="earning", amount=charge, rental_id=rental.id,
                   reference=f"Rental #{rental.id} · {node.gpu_model} · {minutes} min")
    if refund:
        renter.balance += refund
        record_txn(db, renter, type="refund", amount=refund, rental_id=rental.id,
                   reference=f"Rental #{rental.id} · {reason} · unused escrow")
    if active:
        close_waiting(db, rental, min(now, rental.ends_at or now))
        if node.status == "busy":
            node.status = "online"
        if reason in ("completed", "interrupted"):
            node.sessions_count = (node.sessions_count or 0) + 1
        if reason == "interrupted":
            from job_execution import interrupt_rental, latest_report
            # At normal expiry a reachable worker may still be uploading final results.
            expiring = rental.ends_at and now >= rental.ends_at
            if lost or not expiring or node.status == "offline" or not _live(latest_report(db, node.id), now):
                interrupt_rental(db, rental.id, through or rental.started_at or now)
            node.interrupted_count = (node.interrupted_count or 0) + 1
    rental.status = reason
    rental.used_minutes = minutes
    rental.actual_cost = charge
    db.flush()


def settle_if_due(db, rental, node, now, *, invalid_report=False):
    """Run before a new heartbeat can hide a gap, and from the background sweep."""
    if rental.status != "active" or not rental.escrow_txn_id:
        return
    expired = rental.ends_at and now >= rental.ends_at
    interrupted = invalid_report or node.status in ("removed", "flagged", "offline")
    if not expired and not interrupted:
        last = last_valid(db, rental, now, lock=True) or rental.started_at
        interrupted = not last or now - last > report_timeout() or bool(_lost_contact(db, rental, node, now))
    if expired or interrupted:
        settle(db, rental, node, "interrupted" if interrupted else "completed", now)


def refund_charge(db, rental, node, admin_id, reason):
    """Reverse one settled compute charge. Never touch other rentals' escrow."""
    amount = rental.actual_cost
    if rental.status not in ("completed", "interrupted", "cancelled") or not amount or amount <= 0:
        raise HTTPException(409, "There is no outstanding compute charge to refund.")
    ids = {rental.renter_id, node.host_id}
    wallets = {uid: get_or_create_wallet(db, uid, lock=True) for uid in sorted(ids)}
    renter, host = wallets[rental.renter_id], wallets[node.host_id]
    rows = (db.query(Transaction).filter(Transaction.rental_id == rental.id,
            Transaction.type.in_(("charge", "earning", "reversal"))).with_for_update().all())
    if len(rows) != 2 or {(t.type, t.wallet_id, t.amount) for t in rows} != {
            ("charge", renter.id, -amount), ("earning", host.id, amount)}:
        raise HTTPException(409, "Charge and earnings records do not match.")
    if host.balance < amount:
        raise HTTPException(409, "Insufficient available host credit for reversal. No funds were moved.")
    ref = f"Rental #{rental.id} · admin #{admin_id} · {reason}"
    host.balance -= amount
    record_txn(db, host, type="reversal", amount=-amount, reference=ref, rental_id=rental.id)
    renter.balance += amount
    record_txn(db, renter, type="refund", status="corrected", amount=amount,
               reference=ref, rental_id=rental.id)
    rental.actual_cost = Decimal(0)
