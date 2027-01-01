# Add a private note to a job (new table)

[Index](../00%20INDEX.md) · F8 Job Submission · Database · API · Backend · Frontend

A text box on the job page, saved in its own table.

## backend/models.py

### 1. Create the table

**Find** · [open line 299](../../../backend/models.py#L299)

```python
class RentalQueue(Base):
```

**Add above** (paste at the start of the found line)

```python
class JobNote(Base):
    __tablename__ = "job_notes"

    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), primary_key=True, autoincrement=False)
    text = Column(String(1000), nullable=False, default="")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


```

## backend/schemas.py

### 2. Describe the input

**Find** · [open line 150](../../../backend/schemas.py#L150)

```python
class JobOut(BaseModel):
```

**Add above** (paste at the start of the found line)

```python
class JobNoteIn(BaseModel):
    text: str = Field(max_length=1000)


```

## backend/routers/jobs.py

### 3. Import both

**Find** · [open line 22](../../../backend/routers/jobs.py#L22)

```python
from models import JobOutput, JobRecovery, Job, JobLog, JobRun, Node, QueueEntry, Rental, User, Workspace
```

**Replace it with**

```python
from models import JobNote, JobOutput, JobRecovery, Job, JobLog, JobRun, Node, QueueEntry, Rental, User, Workspace
```

### 4. Import the schema

**Find** · [open line 24](../../../backend/routers/jobs.py#L24)

```python
from schemas import JobCreate, JobOut, QueueOrder, QueueSettings
```

**Replace it with**

```python
from schemas import JobCreate, JobNoteIn, JobOut, QueueOrder, QueueSettings
```

### 5. Add the endpoints

**Find** · [open line 240](../../../backend/routers/jobs.py#L240)

```python
@router.get("/{job_id}/studio", tags=["F9 · Training Studio"], summary="Rental, telemetry and saved files for my job")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/{job_id}/note", summary="Read my note")
def get_note(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    _owned(db, user, job_id)
    note = db.get(JobNote, job_id)
    return {"text": note.text if note else "", "updated_at": note.updated_at if note else None}


@router.put("/{job_id}/note", summary="Save my note")
def save_note(job_id: int, payload: JobNoteIn, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    _owned(db, user, job_id)
    note = db.get(JobNote, job_id) or JobNote(job_id=job_id)
    note.text = payload.text.strip()
    db.add(note)
    db.commit()
    return get_note(job_id, db, user)


```

### 6. Delete the note together with its job

**Find** · [open line 302](../../../backend/routers/jobs.py#L302)

```python
    if not db.query(Job).filter(Job.id == job_id, Job.status.in_(("draft", "queued"))).delete():
```

**Add above** (paste at the start of the found line)

```python
    if db.get(Job, job_id).status in ("draft", "queued"):
        db.query(JobNote).filter_by(job_id=job_id).delete()
```

## frontend/src/features/jobs/JobNote.jsx

### 7. Create this new file

**New file** `frontend/src/features/jobs/JobNote.jsx`

```jsx
import { useEffect, useState } from 'react'
import { api } from '../../core/api'
import { timeAgo } from '../../core/format'
import { Alert } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

export default function JobNote({ id }) {
  const { data, error, setData } = useFetch(`/jobs/${id}/note`)
  const [text, setText] = useState('')
  const [problem, setProblem] = useState(null)
  useEffect(() => { if (data) setText(data.text) }, [data])      // fill the box when the note arrives

  const save = async () => {
    setProblem(null)
    try {
      setData(await api(`/jobs/${id}/note`, { method: 'PUT', body: { text } }))
    } catch (e) {
      setProblem(e.message)
    }
  }

  return (
    <section className="card stack" style={{ gap: 10 }}>
      <div className="section-title" style={{ margin: 0 }}>My note</div>
      <Alert>{error || problem}</Alert>
      <textarea className="input" rows={3} maxLength={1000} aria-label="Job note" placeholder="What did you change in this run?"
        value={text} disabled={!data} onChange={(e) => setText(e.target.value)} />
      <div className="between">
        <small className="muted">{data?.updated_at ? `Saved ${timeAgo(data.updated_at)}` : 'Not saved yet'}</small>
        <button className="btn btn-outline btn-sm" disabled={!data || text === data.text} onClick={save}>Save note</button>
      </div>
    </section>
  )
}
```

## frontend/src/features/jobs/JobDetail.jsx

### 8. Import it

**Find** · [open line 8](../../../frontend/src/features/jobs/JobDetail.jsx#L8)

```jsx
import Terminal from './Terminal'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import JobNote from './JobNote'
```

### 9. Show it on the page

**Find** · [open line 207](../../../frontend/src/features/jobs/JobDetail.jsx#L207)

```jsx
      {draft ? <RunSpec job={job} /> : <>
```

**Add above** (paste at the start of the found line)

```jsx
      <div style={{ marginBottom: 16 }}><JobNote id={id} /></div>
```

## Check it

Restart the backend, write a note, save and refresh.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: job note; comment on job; description; tags; text area; one to one table; save text

<!-- made by _build/build.py, edits here are lost -->
