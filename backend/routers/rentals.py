"""F11 · GPU Rentals & Fixed Hourly Pricing  (Member-2)

The ONLY place rentals are created and escrow is reserved. A researcher rents
whole hours at the host's current rate; that rate is LOCKED on the rental and a
later price change never affects a running session. F1 only discovers a node;
F8 only consumes an active rental.
"""
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user, require_host
from models import Node, Rental, User
from billing import (
    credit_earning,
    get_or_create_wallet,
    record_txn,
    release_escrow,
    reserve_escrow,
)
from schemas import CompleteRental, ExtendRental, PricingUpdate, RentalCreate, RentalOut

router = APIRouter(prefix="/rentals", tags=["F11 · Rentals & Pricing"])


def _serialize(rental: Rental, db: Session) -> dict:
    node = db.get(Node, rental.node_id)
    return {
        "id": rental.id,
        "node_id": rental.node_id,
        "node_gpu_model": node.gpu_model if node else None,
        "host_name": node.host.full_name if node and node.host else None,
        "renter_id": rental.renter_id,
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


# ─────────────────── Researcher: rent & manage ───────────────────
@router.post("", response_model=RentalOut, status_code=201, summary="Rent a GPU (reserve escrow)")
def rent_gpu(payload: RentalCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    node = db.get(Node, payload.node_id)
    if node is None:
        raise HTTPException(status_code=404, detail="Node not found.")
    if not node.accept_new_rentals:
        raise HTTPException(status_code=409, detail="This node is not accepting new rentals.")

    wallet = get_or_create_wallet(db, user.id)
    locked_rate = node.hourly_rate
    max_cost = Decimal(locked_rate) * payload.hours

    rental = Rental(
        node_id=node.id,
        renter_id=user.id,
        hours=payload.hours,
        locked_rate=locked_rate,
        max_cost=max_cost,
        start_mode=payload.start_mode,
        status="requested",
    )
    db.add(rental)
    db.flush()  # get rental.id for the escrow reference

    escrow = reserve_escrow(db, wallet, float(max_cost),
                            reference=f"Rental #{rental.id} · {node.gpu_model}", rental_id=rental.id)
    rental.escrow_txn_id = escrow.id

    # Auto-accept when the node is free and the researcher wants it now.
    if node.status != "busy" and payload.start_mode == "now":
        rental.status = "active"
        rental.started_at = datetime.utcnow()
        rental.ends_at = rental.started_at + timedelta(hours=payload.hours)
        node.status = "busy"
        node.sessions_count = (node.sessions_count or 0) + 1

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
    rentals = query.order_by(Rental.created_at.desc()).all()
    return [_serialize(r, db) for r in rentals]


# ─────────────────── Host: pricing & requests ───────────────────
@router.get("/host/requests", response_model=list[RentalOut], summary="Pending rental requests (host)")
def host_requests(db: Session = Depends(get_db), host: User = Depends(require_host)):
    rentals = (
        db.query(Rental).join(Node, Rental.node_id == Node.id)
        .filter(Node.host_id == host.id, Rental.status == "requested")
        .order_by(Rental.created_at.asc()).all()
    )
    return [_serialize(r, db) for r in rentals]


@router.get("/host/active", response_model=list[RentalOut], summary="Active sessions on my nodes (host)")
def host_active(db: Session = Depends(get_db), host: User = Depends(require_host)):
    rentals = (
        db.query(Rental).join(Node, Rental.node_id == Node.id)
        .filter(Node.host_id == host.id, Rental.status == "active")
        .order_by(Rental.started_at.desc()).all()
    )
    return [_serialize(r, db) for r in rentals]


@router.put("/host/nodes/{node_id}/pricing", summary="Set a node's rate (host) — future rentals only")
def update_pricing(node_id: int, payload: PricingUpdate, db: Session = Depends(get_db),
                   host: User = Depends(require_host)):
    node = db.get(Node, node_id)
    if node is None:
        raise HTTPException(status_code=404, detail="Node not found.")
    if node.host_id != host.id:
        raise HTTPException(status_code=403, detail="You can only price your own nodes.")
    if payload.hourly_rate is not None:
        node.hourly_rate = Decimal(str(payload.hourly_rate))
    if payload.accept_new_rentals is not None:
        node.accept_new_rentals = payload.accept_new_rentals
    db.commit()
    return {
        "node_id": node.id,
        "hourly_rate": float(node.hourly_rate),
        "accept_new_rentals": node.accept_new_rentals,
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
    return _serialize(rental, db)


@router.post("/{rental_id}/cancel", response_model=RentalOut, summary="Cancel a rental (researcher)")
def cancel_rental(rental_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rental = db.get(Rental, rental_id)
    if rental is None or rental.renter_id != user.id:
        raise HTTPException(status_code=404, detail="Rental not found.")
    if rental.status not in ("requested", "active"):
        raise HTTPException(status_code=409, detail=f"Cannot cancel a '{rental.status}' rental.")
    wallet = get_or_create_wallet(db, user.id)
    release_escrow(db, wallet, float(rental.max_cost),
                   reference=f"Cancel rental #{rental.id}", rental_id=rental.id)
    node = db.get(Node, rental.node_id)
    if node and node.status == "busy":
        node.status = "online"
    rental.status = "cancelled"
    db.commit()
    db.refresh(rental)
    return _serialize(rental, db)


@router.post("/{rental_id}/approve", response_model=RentalOut, summary="Accept a request (host)")
def approve_rental(rental_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    rental = db.get(Rental, rental_id)
    if rental is None:
        raise HTTPException(status_code=404, detail="Rental not found.")
    node = db.get(Node, rental.node_id)
    if not node or node.host_id != host.id:
        raise HTTPException(status_code=403, detail="Not your node's rental.")
    if rental.status != "requested":
        raise HTTPException(status_code=409, detail=f"Rental is '{rental.status}', not requested.")
    rental.status = "active"
    rental.started_at = datetime.utcnow()
    rental.ends_at = rental.started_at + timedelta(hours=rental.hours)
    node.status = "busy"
    node.sessions_count = (node.sessions_count or 0) + 1
    db.commit()
    db.refresh(rental)
    return _serialize(rental, db)


@router.post("/{rental_id}/decline", response_model=RentalOut, summary="Decline a request (host)")
def decline_rental(rental_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    rental = db.get(Rental, rental_id)
    if rental is None:
        raise HTTPException(status_code=404, detail="Rental not found.")
    node = db.get(Node, rental.node_id)
    if not node or node.host_id != host.id:
        raise HTTPException(status_code=403, detail="Not your node's rental.")
    if rental.status != "requested":
        raise HTTPException(status_code=409, detail=f"Rental is '{rental.status}', not requested.")
    renter_wallet = get_or_create_wallet(db, rental.renter_id)
    release_escrow(db, renter_wallet, float(rental.max_cost),
                   reference=f"Declined rental #{rental.id}", rental_id=rental.id)
    rental.status = "cancelled"
    db.commit()
    db.refresh(rental)
    return _serialize(rental, db)


@router.post("/{rental_id}/extend", response_model=RentalOut, summary="Extend an active rental (researcher)")
def extend_rental(rental_id: int, payload: ExtendRental, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    rental = db.get(Rental, rental_id, with_for_update=True)
    if rental is None or rental.renter_id != user.id:
        raise HTTPException(status_code=404, detail="Rental not found.")
    if rental.status != "active" or not rental.ends_at or rental.ends_at <= datetime.utcnow():
        raise HTTPException(status_code=409, detail="Only an active, unexpired rental can be extended.")
    extra = Decimal(rental.locked_rate) * payload.hours
    wallet = get_or_create_wallet(db, user.id)
    reserve_escrow(db, wallet, float(extra),
                   reference=f"Extend rental #{rental.id} +{payload.hours}h", rental_id=rental.id)
    rental.hours += payload.hours
    rental.max_cost = Decimal(rental.max_cost) + extra
    rental.ends_at += timedelta(hours=payload.hours)
    db.commit()
    db.refresh(rental)
    return _serialize(rental, db)


@router.post("/{rental_id}/complete", response_model=RentalOut,
             summary="Finish a rental — charge actual use, refund the rest, pay the host")
def complete_rental(rental_id: int, payload: CompleteRental, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    rental = db.get(Rental, rental_id)
    if rental is None:
        raise HTTPException(status_code=404, detail="Rental not found.")
    node = db.get(Node, rental.node_id)
    is_owner_host = node and node.host_id == user.id
    if rental.renter_id != user.id and not is_owner_host and not user.is_admin:
        raise HTTPException(status_code=403, detail="Not your rental.")
    if rental.status != "active":
        raise HTTPException(status_code=409, detail="Only an active rental can be completed.")

    used_minutes = payload.used_minutes if payload.used_minutes is not None else rental.hours * 60
    used_minutes = min(used_minutes, rental.hours * 60)
    actual = (Decimal(rental.locked_rate) * used_minutes / Decimal(60)).quantize(Decimal("0.01"))
    if actual > Decimal(rental.max_cost):
        actual = Decimal(rental.max_cost)
    unused = Decimal(rental.max_cost) - actual

    renter_wallet = get_or_create_wallet(db, rental.renter_id)
    if unused > 0:
        release_escrow(db, renter_wallet, float(unused),
                       reference=f"Unused time · rental #{rental.id}", rental_id=rental.id)
    # Consume the used portion out of escrow (money already left balance at reserve time).
    renter_wallet.reserved -= actual
    if renter_wallet.reserved < 0:
        renter_wallet.reserved = Decimal("0")
    record_txn(db, renter_wallet, type="charge", amount=-float(actual), status="settled",
               reference=f"Compute · rental #{rental.id}", rental_id=rental.id)

    if node:
        host_wallet = get_or_create_wallet(db, node.host_id)
        credit_earning(db, host_wallet, float(actual),
                       reference=f"Payout · {node.gpu_model} · rental #{rental.id}", rental_id=rental.id)
        if node.status == "busy":
            node.status = "online"

    rental.status = "completed"
    rental.used_minutes = used_minutes
    rental.actual_cost = actual
    db.commit()
    db.refresh(rental)
    return _serialize(rental, db)
