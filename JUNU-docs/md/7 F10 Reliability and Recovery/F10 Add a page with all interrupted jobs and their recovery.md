# Add a page with all interrupted jobs and their recovery

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · API · Backend · Frontend

A new page "Recoveries" lists each interrupted job, the checkpoint that was used, the replacement job and the result.

## backend/routers/jobs.py

### 1. Add the endpoint, above the paths with a job id

**Find** · [open line 110](../../../backend/routers/jobs.py#L110)

```python
@router.get("/queues/{rental_id}", summary="Running and pending jobs on my rental")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/recoveries", summary="My interrupted jobs and how they were recovered")
def recoveries(db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    rows = (db.query(Job, JobRecovery).outerjoin(JobRecovery, JobRecovery.source_id == Job.id)
            .filter(Job.user_id == user.id, Job.status == "interrupted", Job.started_at.isnot(None))
            .order_by(Job.finished_at.desc(), Job.id.desc()).limit(50).all())
    result = []
    for job, record in rows:
        child = db.get(Job, record.replacement_id) if record else None
        checkpoint = db.get(JobOutput, record.checkpoint_id) if record else None
        outcome = ("not resumed" if child is None else "recovered" if child.status == "completed"
                   else "in progress" if child.status in ("queued", "running") else "failed again")
        result.append({"id": job.id, "name": job.name, "interrupted_at": job.finished_at, "outcome": outcome,
                       "checkpoint": checkpoint.path if checkpoint else None,
                       "replacement_id": child.id if child else None})
    return result


```

## frontend/src/features/jobs/Recoveries.jsx

### 2. Create this new file

**New file** `frontend/src/features/jobs/Recoveries.jsx`

```jsx
import { Link } from 'react-router-dom'
import { dateTime } from '../../core/format'
import { Alert, Empty, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

const COLOURS = { recovered: 'ok', 'in progress': 'accent', 'failed again': 'err', 'not resumed': 'off' }

export default function Recoveries() {
  const { data, error, loading } = useFetch('/jobs/recoveries')
  const rows = data || []
  return <>
    <div className="page-head"><div><h1>Recoveries</h1><p>Jobs that were interrupted, and what happened next</p></div></div>
    <Alert>{error}</Alert>
    {loading && !data && <Loading />}
    {data && <div className="panel table-wrap">
      {!rows.length && <Empty title="No interrupted jobs">Interrupted jobs appear here.</Empty>}
      {rows.length > 0 && <table className="table stack-table">
        <thead><tr><th>Job</th><th>Interrupted</th><th>Checkpoint</th><th>Replacement</th><th>Outcome</th></tr></thead>
        <tbody>{rows.map(r => <tr key={r.id}>
          <td className="t-main"><Link to={'/jobs/' + r.id}>{r.name}</Link></td>
          <td className="muted" data-label="Interrupted">{dateTime(r.interrupted_at)}</td>
          <td data-label="Checkpoint">{r.checkpoint || '—'}</td>
          <td data-label="Replacement">{r.replacement_id ? <Link className="btn-link" to={'/jobs/' + r.replacement_id}>Job #{r.replacement_id}</Link> : '—'}</td>
          <td data-label="Outcome"><span className={'badge ' + COLOURS[r.outcome]}>{r.outcome}</span></td>
        </tr>)}</tbody>
      </table>}
    </div>}
  </>
}
```

## frontend/src/features/jobs/index.jsx

### 3. Import the page

**Find** · [open line 5](../../../frontend/src/features/jobs/index.jsx#L5)

```jsx
import JobQueue from './JobQueue'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import Recoveries from './Recoveries'
```

### 4. Give it an address and a tab

**Find** · [open line 11](../../../frontend/src/features/jobs/index.jsx#L11)

```jsx
  { path: '/jobs/queue', element: <JobQueue />, capability: 'researcher' },
```

**Add below** (paste at the start of the line **after** it)

```jsx
  { path: '/jobs/recoveries', element: <Recoveries />, capability: 'researcher', nav: { label: 'Recoveries', order: 35 } },
```

## How to explain it

No new table is needed. `job_recoveries` already connects the old job, the checkpoint and the new job, and the status of the new job is the outcome. The path must be above `/{job_id}`, because FastAPI takes the first path that fits.

---

Search words: recovery history; list interrupted jobs; outcome; new page; recovered jobs; report; log

<!-- made by _build/build.py, edits here are lost -->
