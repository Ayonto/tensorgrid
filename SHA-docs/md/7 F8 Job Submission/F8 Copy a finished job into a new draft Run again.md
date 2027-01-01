# Copy a finished job into a new draft (Run again)

[Index](../00%20INDEX.md) · F8 Job Submission · API · Backend · Frontend

Creates a draft with the same settings. The user then reviews and launches it.

## backend/routers/jobs.py

### 1. Add the endpoint

**Find** · [open line 278](../../../backend/routers/jobs.py#L278)

```python
@router.post("/{job_id}/stop", response_model=JobOut, summary="Cancel a queued job or request worker shutdown")
```

**Add above** (paste at the start of the found line)

```python
@router.post("/{job_id}/copy", response_model=JobOut, status_code=201, summary="Copy a finished job into a new draft")
def copy_job(job_id: int, db: Session = Depends(get_db), user: User = Depends(require_researcher)):
    source = _owned(db, user, job_id)
    if source.status in ("draft", "queued", "running"):
        raise HTTPException(409, "Only a finished job can be copied.")
    fields = ("rental_id", "workspace_drive_folder", "entry_command", "arguments", "python_version",
              "dependency_file", "output_dir", "checkpoint_dir")
    # Prefer a rental that is still running. An ended rental cannot launch anything.
    rentals = job_rentals(db, user)["rentals"]
    job = Job(**{f: getattr(source, f) for f in fields}, user_id=user.id, status="draft",
              name=source.name[:112] + " (copy)")
    if rentals and source.rental_id not in [r["id"] for r in rentals]:
        job.rental_id = rentals[0]["id"]
    db.add(job)
    db.commit()
    return get_job(job.id, db, user)


```

## frontend/src/features/jobs/JobDetail.jsx

### 2. Add the click function

**Find** · [open line 171](../../../frontend/src/features/jobs/JobDetail.jsx#L171)

```jsx
  const results = <Results files={files} job={job} live={live} />
```

**Add above** (paste at the start of the found line)

```jsx
  const copyJob = async () => {
    setProblem(null)
    try {
      const copy = await api('/jobs/' + id + '/copy', { method: 'POST' })
      navigate('/jobs/' + copy.id)
    } catch (e) {
      setProblem(e.message)
    }
  }

```

### 3. Add the button

**Find** · [open line 180](../../../frontend/src/features/jobs/JobDetail.jsx#L180)

```jsx
          {rental && (live || draft || job.status === 'interrupted') &&
```

**Add above** (paste at the start of the found line)

```jsx
          {!live && !draft && <button className="btn btn-primary" onClick={copyJob}>Run again</button>}
```

---

Search words: duplicate job; clone; run again; retry failed job; copy; rerun

<!-- made by _build/build.py, edits here are lost -->
