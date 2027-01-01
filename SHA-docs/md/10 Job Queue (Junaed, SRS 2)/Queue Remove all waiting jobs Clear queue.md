# Remove all waiting jobs (Clear queue)

[Index](../00%20INDEX.md) · Job Queue (Junaed, SRS 2) · API · Backend · Frontend

Stops every waiting job of the rental. The running job continues.

## backend/routers/jobs.py

### 1. Add the endpoint

**Find** · [open line 173](../../../backend/routers/jobs.py#L173)

```python
@router.delete("/queues/{rental_id}/jobs/{job_id}", summary="Remove a pending job without stopping a running job")
```

**Add above** (paste at the start of the found line)

```python
@router.delete("/queues/{rental_id}/jobs", summary="Remove all pending jobs on my rental")
def clear_queue(rental_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    rental = _my_rental(db, user, rental_id, edit=True)
    (db.query(Job).filter_by(rental_id=rental.id, user_id=user.id, status="queued")
     .update({Job.status: "stopped", Job.finished_at: datetime.utcnow()}))
    db.commit()
    return get_queue(rental_id, db, user)


```

## frontend/src/features/jobs/JobQueue.jsx

### 2. Add the button

**Find** · [open line 82](../../../frontend/src/features/jobs/JobQueue.jsx#L82)

```jsx
      <Link className="btn btn-primary" to={addJob}>+ Add job</Link>
    </QueueHeader> : <QueueHeader
```

**Replace it with**

```jsx
      <button className="btn btn-danger" disabled={blocked || !queue.pending.length}
        onClick={() => window.confirm('Remove all waiting jobs?') && change('DELETE', '/jobs')}>Clear queue</button>
      <Link className="btn btn-primary" to={addJob}>+ Add job</Link>
    </QueueHeader> : <QueueHeader
```

---

Search words: clear queue; empty queue; cancel all jobs; remove all

<!-- made by _build/build.py, edits here are lost -->
