# Draw GPU temperature and usage over time

[Index](../00%20INDEX.md) · F9 Training Studio · API · Backend · Frontend

A new endpoint returns the worker reports made during the job, and two charts show them. It reuses the chart of the Telemetry page.

## backend/training_studio.py

### 1. Read the reports made during this job

**Find** · [open line 26](../../../backend/training_studio.py#L26)

```python
def snapshot(db: Session, job: dict) -> dict:
```

**Add above** (paste at the start of the found line)

```python
def telemetry_history(db: Session, job: dict) -> list[dict]:
    rental = db.get(Rental, job["rental_id"]) if job["rental_id"] else None
    if not rental or not job["started_at"]:
        return []
    until = min(datetime.utcnow(), job["finished_at"] or datetime.max, rental.ends_at or datetime.max)
    rows = (db.query(NodeTelemetry)
            .filter(NodeTelemetry.node_id == rental.node_id, NodeTelemetry.reported_at.between(job["started_at"], until))
            .order_by(NodeTelemetry.reported_at).all())
    step = max(1, len(rows) // 200)                  # never send more than about 200 points
    return [_sample(row) for row in rows[::step]]


```

## backend/routers/jobs.py

### 2. Add the endpoint

**Find** · [open line 245](../../../backend/routers/jobs.py#L245)

```python
@router.get("/{job_id}/logs", summary="Read captured process output in order")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/{job_id}/telemetry", tags=["F9 · Training Studio"], summary="Worker reports made during my job")
def job_telemetry(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    return training_studio.telemetry_history(db, get_job(job_id, db, user))


```

## frontend/src/features/jobs/TelemetryCharts.jsx

### 3. Create this new file

**New file** `frontend/src/features/jobs/TelemetryCharts.jsx`

```jsx
import { toDate } from '../../core/format'
import LineChart from '../telemetry/LineChart'
import { useSnapshot } from '../wallet/useSnapshot'

export default function TelemetryCharts({ id, live }) {
  const { data } = useSnapshot([`/jobs/${id}/telemetry`], live ? 10000 : 0)
  const reports = data?.[0] || []
  if (reports.length < 2) return null
  const points = (key) => reports.map((r) => ({ t: toDate(r.at), v: r[key] }))
  const span = { from: toDate(reports[0].at), to: toDate(reports[reports.length - 1].at) }
  return (
    <section className="panel">
      <div className="panel-head"><h3>GPU during this job</h3></div>
      <div className="panel-body stack">
        <LineChart title="Temperature" unit="°C" yMax={100} points={points('gpu_temp_c')} {...span} />
        <LineChart title="GPU usage" unit="%" yMax={100} points={points('gpu_util_pct')} {...span} />
      </div>
    </section>
  )
}
```

## frontend/src/features/jobs/JobDetail.jsx

### 4. Import it

**Find** · [open line 8](../../../frontend/src/features/jobs/JobDetail.jsx#L8)

```jsx
import Terminal from './Terminal'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import TelemetryCharts from './TelemetryCharts'
```

### 5. Show it under the log

**Find** · [open line 212](../../../frontend/src/features/jobs/JobDetail.jsx#L212)

```jsx
            <Terminal id={id} live={live} connected={!error} />
```

**Add below** (paste at the start of the line **after** it)

```jsx
            <TelemetryCharts id={id} live={live} />
```

## How to explain it

Only reports between the job's start and end are returned, so a researcher cannot see what the node did for other people. Telemetry older than 24 hours is deleted (`prune` in node_health.py), so old jobs show no chart.

---

Search words: telemetry history; GPU graph; temperature chart; usage over time; VRAM graph

<!-- made by _build/build.py, edits here are lost -->
