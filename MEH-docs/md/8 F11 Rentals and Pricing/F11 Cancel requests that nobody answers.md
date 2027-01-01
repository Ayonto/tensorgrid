# Cancel requests that nobody answers

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Backend

A request that waits longer than 24 hours is cancelled, and the escrow goes back to the researcher. The background check that runs every 10 seconds does this.

## backend/node_health.py

### 1. Add the function

**Find** · [open line 88](../../../backend/node_health.py#L88)

```python
def prune(db: Session, node_id: int, now: datetime | None = None) -> None:
```

**Add above** (paste at the start of the found line)

```python
REQUEST_HOURS = 24


def expire_requests(db: Session, now: datetime) -> int:
    """Give the escrow back when a host did not answer in time."""
    from billing import settle
    from models import RentalNotice
    old = db.query(Rental.id).filter(Rental.status == "requested",
                                     Rental.created_at < now - timedelta(hours=REQUEST_HOURS)).all()
    for (rental_id,) in old:
        rental, node = lock_rental(db, rental_id)
        if rental.status == "requested":           # the host may have answered just now
            settle(db, rental, node, "cancelled", now)
            for person in (rental.renter_id, node.host_id):
                db.add(RentalNotice(rental_id=rental.id, recipient_id=person, event="cancelled", hours=rental.hours))
        db.commit()
    return len(old)


```

### 2. Call it in the background check

**Find** · [open line 101](../../../backend/node_health.py#L101)

```python
            expire_jobs(db, datetime.utcnow())
```

**Add below** (paste at the start of the line **after** it)

```python
            expire_requests(db, datetime.utcnow())
```

## Check it

Set `REQUEST_HOURS = 0.1` for a moment. In the practice data, Ayesha's request is 20 minutes old and disappears after about 10 seconds.

## How to explain it

It uses the same `settle` function as a normal cancel, so money is returned in only one way. The lock and the second status check protect against a host who accepts at the same moment.

---

Search words: request timeout; auto cancel after 24 hours; expire pending request; host does not answer; background job; scheduled task

<!-- made by _build/build.py, edits here are lost -->
