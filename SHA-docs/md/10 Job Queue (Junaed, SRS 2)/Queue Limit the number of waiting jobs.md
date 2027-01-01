# Limit the number of waiting jobs

[Index](../00%20INDEX.md) · Job Queue (Junaed, SRS 2) · API · Backend

At most 5 jobs can wait on one rental. Drafts do not count.

## backend/routers/jobs.py

### 1. Choose the limit

**Find** · [open line 29](../../../backend/routers/jobs.py#L29)

```python
def require_researcher(user: User = Depends(get_current_user)):
```

**Add above** (paste at the start of the found line)

```python
MAX_WAITING_JOBS = 5


```

### 2. Check inside the lock, so two requests cannot both pass

**Find** · [open line 209](../../../backend/routers/jobs.py#L209)

```python
        raise HTTPException(409, "This rental has ended.")
```

**Add below** (paste at the start of the line **after** it)

```python
    if not spec.as_draft:
        waiting = db.query(Job).filter_by(rental_id=rental.id, status="queued").count()
        if waiting >= MAX_WAITING_JOBS:
            raise HTTPException(409, f"The queue is full. At most {MAX_WAITING_JOBS} jobs can wait.")
```

---

Search words: maximum queue length; limit jobs; queue full; only 5 jobs; max waiting jobs

<!-- made by _build/build.py, edits here are lost -->
