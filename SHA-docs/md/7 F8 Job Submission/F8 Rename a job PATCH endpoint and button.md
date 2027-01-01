# Rename a job (PATCH endpoint and button)

[Index](../00%20INDEX.md) · F8 Job Submission · API · Backend · Frontend

A Rename button on the job page. This is the example for any "edit one value" task.

## backend/schemas.py

### 1. Describe and check the input

**Find** · [open line 150](../../../backend/schemas.py#L150)

```python
class JobOut(BaseModel):
```

**Add above** (paste at the start of the found line)

```python
class JobRename(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)


```

## backend/routers/jobs.py

### 2. Import it

**Find** · [open line 24](../../../backend/routers/jobs.py#L24)

```python
from schemas import JobCreate, JobOut, QueueOrder, QueueSettings
```

**Replace it with**

```python
from schemas import JobCreate, JobOut, JobRename, QueueOrder, QueueSettings
```

### 3. Add the endpoint

**Find** · [open line 240](../../../backend/routers/jobs.py#L240)

```python
@router.get("/{job_id}/studio", tags=["F9 · Training Studio"], summary="Rental, telemetry and saved files for my job")
```

**Add above** (paste at the start of the found line)

```python
@router.patch("/{job_id}", response_model=JobOut, summary="Rename my job")
def rename_job(job_id: int, payload: JobRename, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    job = _owned(db, user, job_id, lock=True)
    job.name = payload.name
    db.commit()
    return get_job(job.id, db, user)


```

## frontend/src/features/jobs/JobDetail.jsx

### 4. Add the click function

**Find** · [open line 171](../../../frontend/src/features/jobs/JobDetail.jsx#L171)

```jsx
  const results = <Results files={files} job={job} live={live} />
```

**Add above** (paste at the start of the found line)

```jsx
  const rename = async () => {
    const name = window.prompt('New job name', job.name)
    if (!name?.trim() || name === job.name) return
    setProblem(null)
    try {
      await api('/jobs/' + id, { method: 'PATCH', body: { name } })
      setNotice('Job renamed.')
      reload()
    } catch (e) {
      setProblem(e.message)
    }
  }

```

### 5. Add the button

**Find** · [open line 180](../../../frontend/src/features/jobs/JobDetail.jsx#L180)

```jsx
          {rental && (live || draft || job.status === 'interrupted') &&
```

**Add above** (paste at the start of the found line)

```jsx
          <button className="btn btn-ghost" onClick={rename}>Rename</button>
```

## How to explain it

PATCH changes part of a record, PUT replaces it. `_owned()` makes sure that the job belongs to the signed-in user. Otherwise it answers 404, so nobody can learn which job ids exist.

---

Search words: edit job; rename; update job name; patch endpoint; edit button; update operation

<!-- made by _build/build.py, edits here are lost -->
