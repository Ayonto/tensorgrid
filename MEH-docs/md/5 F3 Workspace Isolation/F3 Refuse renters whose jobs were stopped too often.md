# Refuse renters whose jobs were stopped too often

[Index](../00%20INDEX.md) · F3 Workspace Isolation · API · Backend

A rule for new rentals: who had 2 or more jobs stopped by the workspace protection in the last 7 days cannot rent. The number is easy to change.

## backend/routers/rentals.py

### 1. Import the tables and func

**Find** · [open line 16](../../../backend/routers/rentals.py#L16)

```python
from models import Node, NodeBookingPolicy, Rental, RentalNotice, RentalQueue, User
```

**Replace it with**

```python
from sqlalchemy import func
from models import Job, Node, NodeBookingPolicy, Rental, RentalNotice, RentalQueue, User, WorkspaceViolation
```

### 2. Add the rule

**Find** · [open line 104](../../../backend/routers/rentals.py#L104)

```python
@router.post("", response_model=RentalOut, status_code=201, summary="Rent a GPU (reserve escrow)")
```

**Add above** (paste at the start of the found line)

```python
MAX_STOPPED_JOBS = 2


def refuse_repeat_offender(db, user):
    stopped = (db.query(func.count(func.distinct(WorkspaceViolation.job_id))).join(Job, Job.id == WorkspaceViolation.job_id)
               .filter(Job.user_id == user.id, WorkspaceViolation.job_stopped.is_(True),
                       WorkspaceViolation.created_at >= datetime.utcnow() - timedelta(days=7)).scalar())
    if stopped >= MAX_STOPPED_JOBS:
        raise HTTPException(403, f"{stopped} of your jobs were stopped for leaving their workspace. You can rent again later.")


```

### 3. Call it before the rental is made

**Find** · [open line 109](../../../backend/routers/rentals.py#L109)

```python
    require_available(db, node, datetime.utcnow())
    if payload.expected_rate is not None and payload.expected_rate != node.hourly_rate:
```

**Replace it with**

```python
    refuse_repeat_offender(db, user)
    require_available(db, node, datetime.utcnow())
    if payload.expected_rate is not None and payload.expected_rate != node.hourly_rate:
```

## Check it

Practice data has one stopped job, so set `MAX_STOPPED_JOBS = 1`, and try to rent a GPU as Shahriar. The red message appears in the summary box.

## How to explain it

The rule is on the server. Hiding a button in the page would not stop a request from Postman.

---

Search words: ban user; block renter; refuse rental after violations; blacklist; suspend after repeated violations; rule

<!-- made by _build/build.py, edits here are lost -->
