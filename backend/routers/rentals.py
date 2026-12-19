"""F11 · GPU Rentals & Fixed Hourly Pricing  (Member-2)

The ONLY place rentals are created and escrow is reserved. A researcher rents
whole hours at the host's current rate; that rate is LOCKED on the rental and a
later price change never affects a running session. F1 only discovers a node;
F8 only consumes an active rental.
"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from models import AdminEvent
from database import get_db
from deps import get_current_user, require_admin, require_host
from models import Node, NodeBookingPolicy, Rental, RentalNotice, RentalQueue, User
from billing import (
    MAX_MONEY, claim_request, get_or_create_wallet, lock_node, lock_rental, refund_charge, require_available,
    compute_cost, last_valid, reserve_escrow, settle, settle_if_due, verify_hold,
)
from schemas import CompleteRental, ExtendRental, PricingUpdate, RefundCharge, RentalCreate, RentalNoticeOut, RentalOut

router = APIRouter(prefix="/rentals", tags=["F11 · Rentals & Pricing"])


def _serialize(rental: Rental, db: Session, *, for_host=False) -> dict:
    node = db.get(Node, rental.node_id)
    estimate = None
    if for_host and rental.status == "active":
        now = datetime.utcnow()
        through = last_valid(db, rental, min(now, rental.ends_at or now))
        _, estimate = compute_cost(rental, through)
    return {
        "id": rental.id,
        "node_id": rental.node_id,
        "node_gpu_model": node.gpu_model if node else None,
        "host_name": node.host.full_name if node and node.host else None,
        "renter_id": rental.renter_id,
        "renter_name": db.get(User, rental.renter_id).full_name if for_host else None,
        "estimated_cost": estimate,
        "hours": rental.hours,
        "locked_rate": float(rental.locked_rate),
        "max_cost": float(rental.max_cost),
        "status": rental.status,
        "start_mode": rental.start_mode,
        "started_at": rental.started_at,
        "ends_at": rental.ends_at,
        "used_minutes": rental.used_minutes or 0,
        "actual_cost": float(rental.actual_cost or 0),
        "created_at": rental.created_at,
    }


def _notify(db, rental, node, event):
    # The booking, hold and both receipts must commit or roll back together.
    for recipient in (rental.renter_id, node.host_id):
        db.add(RentalNotice(rental_id=rental.id, recipient_id=recipient, event=event, hours=rental.hours))


def _activate(db, rental, node):
    rental.status = "active"
    rental.started_at = datetime.utcnow()
    rental.ends_at = rental.started_at + timedelta(hours=rental.hours)
    node.status = "busy"
    _notify(db, rental, node, "confirmed")


@router.get("/notices", response_model=list[RentalNoticeOut], summary="My recent booking updates")
def notices(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Once a request has a decision, only show the outcome. Keep confirmations
    # after completion so a participant who was offline can still see them.
    rows = (db.query(RentalNotice, Rental.locked_rate, Node.id, Node.gpu_model, Node.host_id,
                     RentalQueue.unstarted_count)
            .select_from(RentalNotice)
            .join(Rental, Rental.id == RentalNotice.rental_id)
            .outerjoin(RentalQueue, RentalQueue.rental_id == Rental.id)
            .join(Node, Node.id == Rental.node_id)
            .filter(RentalNotice.recipient_id == user.id,
                    (RentalNotice.event != "requested") | (Rental.status == "requested"))
            .order_by(RentalNotice.read_at.isnot(None), RentalNotice.created_at.desc(), RentalNotice.id.desc())
            .limit(20).all())
    return [
        {"id": notice.id, "rental_id": notice.rental_id, "node_id": node_id, "gpu_model": gpu,
         "for_host": host_id == user.id, "event": notice.event, "hours": notice.hours,
         "unstarted_count": count if notice.event == "queue_ended" else 0,
         "locked_rate": rate, "amount": rate * notice.hours,
         "created_at": notice.created_at, "read": notice.read_at is not None}
        for notice, rate, node_id, gpu, host_id, count in rows
    ]


@router.post("/notices/{notice_id}/read", summary="Acknowledge my copy of a booking update")
def read_notice(notice_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    notice = db.query(RentalNotice).filter_by(id=notice_id, recipient_id=user.id).first()
    if notice is None:
        raise HTTPException(404, "Booking update not found.")
    if notice.read_at is None:
        notice.read_at = datetime.utcnow()
        db.commit()
    return {"read": True}


# ─────────────────── Researcher: rent & manage ───────────────────
@router.post("", response_model=RentalOut, status_code=201, summary="Rent a GPU (reserve escrow)")
def rent_gpu(payload: RentalCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    node = lock_node(db, payload.node_id)
    if not user.is_researcher or node.host_id == user.id:
        raise HTTPException(403, "Only a researcher renting another host's node can book compute.")
    require_available(db, node, datetime.utcnow())
    if payload.expected_rate is not None and payload.expected_rate != node.hourly_rate:
        raise HTTPException(409, "The price changed. Refresh the listing to review the new rate.")
    policy = db.get(NodeBookingPolicy, node.id, with_for_update=True, populate_existing=True)
    automatic = policy is None or policy.auto_accept
    if payload.expected_auto_accept is not None and payload.expected_auto_accept != automatic:
        raise HTTPException(409, "The host changed how requests are approved. Review the booking again.")
    claim_request(db, user.id, payload.request_id)
    wallet = get_or_create_wallet(db, user.id, lock=True)
    locked_rate = node.hourly_rate
    max_cost = locked_rate * payload.hours
    if max_cost > MAX_MONEY:
        raise HTTPException(422, "Rental cost exceeds the supported wallet limit.")
    if db.query(Rental.id).filter_by(node_id=node.id, renter_id=user.id, status="requested").with_for_update().first():
        raise HTTPException(409, "You already have a pending request for this node.")

    rental = Rental(
        node_id=node.id,
        renter_id=user.id,
        hours=payload.hours,
        locked_rate=locked_rate,
        max_cost=max_cost,
        start_mode=payload.start_mode if automatic else "scheduled",
        status="requested",
    )
    db.add(rental)
    db.flush()  # get rental.id for the escrow reference

    escrow = reserve_escrow(db, wallet, max_cost,
                            reference=f"Rental #{rental.id} · {node.gpu_model}", rental_id=rental.id)
    rental.escrow_txn_id = escrow.id

    # Auto-accept when the node is free and the researcher wants it now.
    if rental.start_mode == "now":
        _activate(db, rental, node)
    else:
        _notify(db, rental, node, "requested")

    db.commit()
    db.refresh(rental)
    return _serialize(rental, db)


@router.get("", response_model=list[RentalOut], summary="My rentals (researcher)")
def my_rentals(db: Session = Depends(get_db), user: User = Depends(get_current_user),
               status_filter: str | None = Query(default=None, alias="status",
                                                  description="requested|active|completed|cancelled|interrupted")):
    query = db.query(Rental).filter(Rental.renter_id == user.id)
    if status_filter:
        query = query.filter(Rental.status == status_filter)
    rentals = query.order_by(Rental.created_at.desc(), Rental.id.desc()).all()
    return [_serialize(r, db) for r in rentals]


# ─────────────────── Host: pricing & requests ───────────────────
@router.get("/host/requests", response_model=list[RentalOut], summary="Pending rental requests (host)")
def host_requests(db: Session = Depends(get_db), host: User = Depends(require_host)):
    rentals = (
        db.query(Rental).join(Node, Rental.node_id == Node.id)
        .filter(Node.host_id == host.id, Rental.status == "requested")
        .order_by(Rental.created_at.asc()).all()
    )
    return [_serialize(r, db, for_host=True) for r in rentals]


@router.get("/host/active", response_model=list[RentalOut], summary="Active sessions on my nodes (host)")
def host_active(db: Session = Depends(get_db), host: User = Depends(require_host)):
    rentals = (
        db.query(Rental).join(Node, Rental.node_id == Node.id)
        .filter(Node.host_id == host.id, Rental.status == "active")
        .order_by(Rental.started_at.desc()).all()
    )
    return [_serialize(r, db, for_host=True) for r in rentals]


@router.put("/host/nodes/{node_id}/pricing", summary="Set a node's rate (host) — future rentals only")
def update_pricing(node_id: int, payload: PricingUpdate, db: Session = Depends(get_db),
                   host: User = Depends(require_host)):
    node = lock_node(db, node_id)
    if node.status == "removed":
        raise HTTPException(404, "Node not found.")
    if node.host_id != host.id:
        raise HTTPException(status_code=403, detail="You can only price your own nodes.")
    if payload.hourly_rate is not None:
        node.hourly_rate = payload.hourly_rate
    if payload.accept_new_rentals is not None:
        node.accept_new_rentals = payload.accept_new_rentals
    if payload.auto_accept is not None:
        node.auto_accept = payload.auto_accept
    db.commit()
    return {
        "node_id": node.id,
        "hourly_rate": float(node.hourly_rate),
        "accept_new_rentals": node.accept_new_rentals,
        "auto_accept": node.auto_accept,
        "note": "New rate applies to future rentals only; active sessions keep their locked rate.",
    }


# ─────────────────── Single rental + actions ───────────────────
@router.get("/{rental_id}", response_model=RentalOut, summary="Rental detail")
def get_rental(rental_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rental = db.get(Rental, rental_id)
    if rental is None:
        raise HTTPException(status_code=404, detail="Rental not found.")
    node = db.get(Node, rental.node_id)
    is_owner_host = node and node.host_id == user.id
    if rental.renter_id != user.id and not is_owner_host and not user.is_admin:
        raise HTTPException(status_code=403, detail="Not your rental.")
    return _serialize(rental, db, for_host=bool(is_owner_host))


@router.post("/{rental_id}/cancel", response_model=RentalOut, summary="Cancel a rental (researcher)")
def cancel_rental(rental_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rental, node = lock_rental(db, rental_id)
    if rental.renter_id != user.id:
        raise HTTPException(404, "Rental not found.")
    was_requested = rental.status == "requested"
    settle(db, rental, node, "cancelled", datetime.utcnow())
    if was_requested:
        _notify(db, rental, node, "cancelled")
    db.commit()
    return _serialize(rental, db)


def _host_request(db, rental_id, host):
    rental, node = lock_rental(db, rental_id)
    if node.host_id != host.id:
        raise HTTPException(403, "Not your node's rental.")
    if rental.status != "requested":
        raise HTTPException(409, "This request is no longer pending.")
    return rental, node


@router.post("/{rental_id}/approve", response_model=RentalOut, summary="Accept a request (host)")
def approve_rental(rental_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    rental, node = _host_request(db, rental_id, host)
    require_available(db, node, datetime.utcnow())
    verify_hold(db, rental, get_or_create_wallet(db, rental.renter_id, lock=True))
    _activate(db, rental, node)
    db.commit()
    return _serialize(rental, db, for_host=True)


@router.post("/{rental_id}/decline", response_model=RentalOut, summary="Decline a request (host)")
def decline_rental(rental_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    rental, node = _host_request(db, rental_id, host)
    settle(db, rental, node, "cancelled", datetime.utcnow())
    _notify(db, rental, node, "declined")
    db.commit()
    return _serialize(rental, db, for_host=True)


@router.post("/{rental_id}/extend", response_model=RentalOut, summary="Extend an active rental (researcher)")
def extend_rental(rental_id: int, payload: ExtendRental, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    rental, node = lock_rental(db, rental_id)
    if rental.renter_id != user.id:
        raise HTTPException(404, "Rental not found.")
    now = datetime.utcnow()
    settle_if_due(db, rental, node, now)
    if rental.status != "active" or not rental.ends_at or rental.ends_at <= now:
        db.commit()
        raise HTTPException(409, "Only an active, unexpired rental can be extended.")
    if payload.expected_hours is not None and payload.expected_hours != rental.hours:
        raise HTTPException(409, "Rental length has already changed. Review the new end time.")
    extra = rental.locked_rate * payload.hours
    if rental.hours + payload.hours > 35_000_000 or rental.max_cost + extra > MAX_MONEY:
        raise HTTPException(422, "Extension exceeds the supported rental limit.")
    claim_request(db, user.id, payload.request_id)
    wallet = get_or_create_wallet(db, user.id, lock=True)
    verify_hold(db, rental, wallet)
    reserve_escrow(db, wallet, extra, reference=f"Extend rental #{rental.id} +{payload.hours}h",
                   rental_id=rental.id)
    rental.hours += payload.hours
    rental.max_cost += extra
    rental.ends_at += timedelta(hours=payload.hours)
    db.commit()
    return _serialize(rental, db)


@router.post("/{rental_id}/complete", response_model=RentalOut, summary="Finish and bill confirmed rental time")
def complete_rental(rental_id: int, payload: CompleteRental | None = None, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    rental, node = lock_rental(db, rental_id)
    if rental.renter_id != user.id and node.host_id != user.id and not user.is_admin:
        raise HTTPException(403, "Not your rental.")
    if rental.status != "active":
        raise HTTPException(409, "Only an active rental can be completed.")
    settle(db, rental, node, "completed", datetime.utcnow())
    if user.id not in (rental.renter_id, node.host_id):
        db.add(AdminEvent(admin_id=user.id, action="complete", resource="rental", target_id=rental_id))
    db.commit()
    return _serialize(rental, db)


@router.post("/{rental_id}/refund", response_model=RentalOut, summary="Reverse an incorrect compute charge (admin)")
def refund_rental(rental_id: int, payload: RefundCharge, db: Session = Depends(get_db),
                  admin: User = Depends(require_admin)):
    rental, node = lock_rental(db, rental_id)
    refund_charge(db, rental, node, admin.id, payload.reason)
    db.add(AdminEvent(admin_id=admin.id, action="refund", resource="rental", target_id=rental_id))
    db.commit()
    return _serialize(rental, db)
