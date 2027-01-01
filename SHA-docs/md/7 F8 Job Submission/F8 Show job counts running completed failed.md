# Show job counts (running, completed, failed)

[Index](../00%20INDEX.md) · F8 Job Submission · API · Backend · Frontend

Number cards above the job table: total, running, completed, failed and hours trained.

## backend/routers/jobs.py

### 1. Import func for COUNT and SUM

**Find** · [open line 10](../../../backend/routers/jobs.py#L10)

```python
from sqlalchemy import and_
```

**Replace it with**

```python
from sqlalchemy import and_, func
```

### 2. Add the endpoint (it must be above /{job_id})

**Find** · [open line 86](../../../backend/routers/jobs.py#L86)

```python
@router.get("/rentals", summary="My active, unexpired rentals and their worker availability")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/summary", summary="My job totals")
def job_summary(db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    counts = dict(db.query(Job.status, func.count(Job.id)).filter(Job.user_id == user.id).group_by(Job.status).all())
    seconds = db.query(func.sum(Job.duration_seconds)).filter(Job.user_id == user.id).scalar() or 0
    return {"total": sum(counts.values()), "by_status": counts, "hours": round(float(seconds) / 3600, 1)}


```

## frontend/src/features/jobs/MyJobs.jsx

### 3. Load the numbers

**Find** · [open line 18](../../../frontend/src/features/jobs/MyJobs.jsx#L18)

```jsx
  const [query, setQuery] = useState('')
```

**Add above** (paste at the start of the found line)

```jsx
  const { data: sum } = useFetch('/jobs/summary')
```

### 4. Draw the cards

**Find** · [open line 43](../../../frontend/src/features/jobs/MyJobs.jsx#L43)

```jsx
      <div className="filterbar jobs-filters" aria-label="Filter by status">
```

**Add above** (paste at the start of the found line)

```jsx
      {sum && (
        <div className="grid cols-4" style={{ marginBottom: 18 }}>
          <div className="kpi"><div className="label">All jobs</div><div className="val">{sum.total}</div></div>
          <div className="kpi"><div className="label">Completed</div><div className="val">{sum.by_status.completed || 0}</div></div>
          <div className="kpi"><div className="label">Failed</div><div className="val">{sum.by_status.failed || 0}</div></div>
          <div className="kpi"><div className="label">Hours trained</div><div className="val">{sum.hours}</div></div>
        </div>
      )}
```

## How to explain it

`GROUP BY status` with `COUNT(id)` gives one row per status, so the whole table is not loaded.

---

Search words: job statistics; count jobs by status; dashboard; success rate; total training hours; group by

<!-- made by _build/build.py, edits here are lost -->
