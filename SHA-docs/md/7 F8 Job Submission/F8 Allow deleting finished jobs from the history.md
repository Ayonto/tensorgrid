# Allow deleting finished jobs from the history

[Index](../00%20INDEX.md) · F8 Job Submission · API · Backend · Frontend

Now only drafts and queued jobs can be deleted. This also allows finished ones, and first deletes the rows that point to the job.

## backend/routers/jobs.py

### 1. Import the extra tables

**Find** · [open line 22](../../../backend/routers/jobs.py#L22)

```python
from models import JobOutput, JobRecovery, Job, JobLog, JobRun, Node, QueueEntry, Rental, User, Workspace
```

**Replace it with**

```python
from models import (JobOutput, JobRecovery, Job, JobLog, JobRun, Node, QueueEntry, Rental, RentalQueue, User,
                    Workspace, WorkspaceViolation)
```

### 2. Delete the connected rows first, then the job

**Find** · [open line 302](../../../backend/routers/jobs.py#L302)

```python
    if not db.query(Job).filter(Job.id == job_id, Job.status.in_(("draft", "queued"))).delete():
        raise HTTPException(409, "Only draft or queued jobs can be deleted.")
    db.query(QueueEntry).filter_by(job_id=job_id).delete()
```

**Replace it with**

```python
    job = db.get(Job, job_id)
    if job.status == "running":
        raise HTTPException(409, "Stop this job before deleting it.")
    if db.get(JobRecovery, job_id):
        raise HTTPException(409, "This job was recovered by a replacement job, so its history is kept.")
    for table in (QueueEntry, JobLog, JobRun, JobOutput):
        db.query(table).filter_by(job_id=job_id).delete()
    db.query(WorkspaceViolation).filter_by(job_id=job_id).update({WorkspaceViolation.job_id: None})
    db.query(RentalQueue).filter_by(paused_by_job_id=job_id).update({RentalQueue.paused_by_job_id: None})
    db.query(Job).filter_by(id=job_id).delete()
```

## frontend/src/features/jobs/JobDetail.jsx

### 3. Add the button

**Find** · [open line 180](../../../frontend/src/features/jobs/JobDetail.jsx#L180)

```jsx
          {rental && (live || draft || job.status === 'interrupted') &&
```

**Add above** (paste at the start of the found line)

```jsx
          {!live && !draft && <button className="btn btn-danger" disabled={busy} onClick={() => setAction('delete')}>Delete job</button>}
```

### 4. Correct the text in the popup

**Find** · [open line 141](../../../frontend/src/features/jobs/JobDetail.jsx#L141)

```jsx
  const confirmLabel = action === 'delete' ? 'Delete draft' :
```

**Replace it with**

```jsx
  const confirmLabel = action === 'delete' ? 'Delete job' :
```

### 5. Explain what is deleted

**Find** · [open line 233](../../../frontend/src/features/jobs/JobDetail.jsx#L233)

```jsx
        <p>{draft ? 'This removes the saved run specification.' : action === 'remove'
```

**Replace it with**

```jsx
        <p>{action === 'delete' ? 'This permanently removes this job and its log. Files in Google Drive stay.' : action === 'remove'
```

## How to explain it

Logs, runs and outputs have a foreign key to the job. The database refuses to delete a job while those rows exist, so they must be deleted first (children before parent).

---

Search words: delete job; remove from history; delete completed job; delete failed job; foreign key; cascade delete

<!-- made by _build/build.py, edits here are lost -->
