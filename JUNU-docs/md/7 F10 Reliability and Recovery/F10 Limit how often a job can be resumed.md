# Limit how often a job can be resumed

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · Backend · API

A replacement job can be interrupted too, and then it can be resumed again. This allows at most 3 recoveries in a row.

## backend/routers/jobs.py

### 1. Count the earlier recoveries

**Find** · [open line 356](../../../backend/routers/jobs.py#L356)

```python
@router.post("/{job_id}/resume", response_model=JobOut, status_code=201)
```

**Add above** (paste at the start of the found line)

```python
MAX_RECOVERIES = 3


def _recoveries_before(db, job_id):
    """Walk back from replacement to original job."""
    count = 0
    while record := db.query(JobRecovery).filter_by(replacement_id=job_id).first():
        count, job_id = count + 1, record.source_id
    return count


```

### 2. Refuse the next one

**Find** · [open line 362](../../../backend/routers/jobs.py#L362)

```python
    observed = (db.query(JobOutput.id).filter_by(job_id=job_id, kind="checkpoint")
```

**Add above** (paste at the start of the found line)

```python
    if _recoveries_before(db, job_id) >= MAX_RECOVERIES:
        raise HTTPException(409, f"This run was already resumed {MAX_RECOVERIES} times. Start a new job instead.")
```

## How to explain it

Each recovery is one row with an old job and a new job. Following the rows backwards gives the whole chain, so no counter column is needed.

---

Search words: maximum resume; limit retries; resume only 3 times; too many recoveries; rule

<!-- made by _build/build.py, edits here are lost -->
