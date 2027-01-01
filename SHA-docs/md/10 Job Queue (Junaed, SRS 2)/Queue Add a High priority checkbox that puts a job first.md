# Add a "High priority" checkbox that puts a job first

[Index](../00%20INDEX.md) · Job Queue (Junaed, SRS 2) · API · Backend · Frontend

A checkbox in the New job form. A high-priority job enters at the front of the queue instead of the end.

## backend/schemas.py

### 1. Accept the choice

**Find** · [open line 147](../../../backend/schemas.py#L147)

```python
    as_draft: bool = False
```

**Add below** (paste at the start of the line **after** it)

```python
    high_priority: bool = False
```

## backend/job_queue.py

### 2. Allow adding at the front

**Find** · [open line 18](../../../backend/job_queue.py#L18)

```python
def enqueue(db, job):
```

**Replace it with**

```python
def enqueue(db, job, *, front=False):
```

### 3. Use a number before the first job

**Find** · [open line 25](../../../backend/job_queue.py#L25)

```python
    rank = (last[0] if last else 0) + 1
```

**Add below** (paste at the start of the line **after** it)

```python
    if front:
        first = (db.query(func.min(QueueEntry.sort_rank)).join(Job, Job.id == QueueEntry.job_id)
                 .filter(Job.rental_id == job.rental_id, Job.status == "queued").scalar())
        rank = (1 if first is None else first) - 1
```

## backend/routers/jobs.py

### 4. Do not try to save the choice as a job column

**Find** · [open line 215](../../../backend/routers/jobs.py#L215)

```python
    job = Job(**payload.model_dump(exclude={"as_draft"}), user_id=user.id,
```

**Replace it with**

```python
    job = Job(**payload.model_dump(exclude={"as_draft", "high_priority"}), user_id=user.id,
```

### 5. Pass it to the queue

**Find** · [open line 218](../../../backend/routers/jobs.py#L218)

```python
    if not payload.as_draft:
        job_queue.enqueue(db, job)
```

**Replace it with**

```python
    if not payload.as_draft:
        job_queue.enqueue(db, job, front=payload.high_priority)
```

### 6. Keep "Resume" working

**Find** · [open line 367](../../../backend/routers/jobs.py#L367)

```python
if k not in ("rental_id", "as_draft")}
```

**Replace it with**

```python
if k not in ("rental_id", "as_draft", "high_priority")}
```

### 7. Same exclusion for a resumed job

**Find** · [open line 383](../../../backend/routers/jobs.py#L383)

```python
    child = Job(**spec.model_dump(exclude={"as_draft"}), user_id=user.id, status="queued")
```

**Replace it with**

```python
    child = Job(**spec.model_dump(exclude={"as_draft", "high_priority"}), user_id=user.id, status="queued")
```

## frontend/src/features/jobs/NewJob.jsx

### 8. Draw the checkbox

**Find** · [open line 101](../../../frontend/src/features/jobs/NewJob.jsx#L101)

```jsx
            <div className="field"><label htmlFor="arguments">Arguments (optional)</label>
```

**Add above** (paste at the start of the found line)

```jsx
            <label className="field" style={{ display: 'block' }}>
              <input type="checkbox" checked={!!spec.high_priority}
                onChange={(e) => setChanges((old) => ({ ...old, high_priority: e.target.checked }))} /> High priority (run before other waiting jobs)
            </label>
```

## How to explain it

Each waiting job has a `sort_rank`. The worker always takes the lowest number. Going to the front means using the lowest number minus one.

---

Search words: priority job; urgent; high priority checkbox; skip the queue; checkbox in form

<!-- made by _build/build.py, edits here are lost -->
