# Stop a job automatically after N minutes

[Index](../00%20INDEX.md) · F8 Job Submission · Database · API · Backend · Frontend

An optional limit in the New job form. The worker asks the server for orders every few seconds, and the server tells it to stop when the time is over.

## backend/models.py

### 1. Add the column to the model

**Find** · [open line 290](../../../backend/models.py#L290)

```python
    checkpoint_dir = Column(String(120), default="checkpoints")
```

**Add below** (paste at the start of the line **after** it)

```python
    max_minutes = Column(Integer, nullable=True)
```

### 2. Add the column to the real table. Run this in a terminal.

**Run in a terminal.** The script says which database it will change, then asks you.

```powershell
cd G:\Tensorgrid\backend
python ..\SHA-docs\templates\add_column.py jobs max_minutes INTEGER
```

## backend/schemas.py

### 3. Accept it

**Find** · [open line 146](../../../backend/schemas.py#L146)

```python
    checkpoint_dir: str = Field(default="checkpoints", min_length=1, max_length=120)
```

**Add below** (paste at the start of the line **after** it)

```python
    max_minutes: int | None = Field(default=None, ge=1, le=100_000)
```

### 4. Return it

**Find** · [open line 162](../../../backend/schemas.py#L162)

```python
    checkpoint_dir: str | None = None
```

**Add below** (paste at the start of the line **after** it)

```python
    max_minutes: int | None = None
```

## backend/routers/jobs.py

### 5. Put it in the answer

**Find** · [open line 62](../../../backend/routers/jobs.py#L62)

```python
        "checkpoint_dir": job.checkpoint_dir,
```

**Add below** (paste at the start of the line **after** it)

```python
        "max_minutes": job.max_minutes,
```

## backend/routers/telemetry.py

### 6. Ask the worker to stop when the time is over

**Find** · [open line 165](../../../backend/routers/telemetry.py#L165)

```python
    if run.stop_requested:
        action = "stopped"
```

**Add above** (paste at the start of the found line)

```python
    if job.max_minutes and now - job.started_at >= timedelta(minutes=job.max_minutes):
        run.stop_requested = True
```

## frontend/src/features/jobs/NewJob.jsx

### 7. Starting value

**Find** · [open line 29](../../../frontend/src/features/jobs/NewJob.jsx#L29)

```jsx
    output_dir: 'outputs', checkpoint_dir: 'checkpoints', ...changes,
```

**Add above** (paste at the start of the found line)

```jsx
    max_minutes: '',
```

### 8. Send a number or nothing

**Find** · [open line 49](../../../frontend/src/features/jobs/NewJob.jsx#L49)

```jsx
        ...spec, arguments: spec.arguments || null, dependency_file: spec.dependency_file || null, as_draft: draft,
```

**Add below** (paste at the start of the line **after** it)

```jsx
        max_minutes: Number(spec.max_minutes) || null,
```

### 9. Draw the input

**Find** · [open line 101](../../../frontend/src/features/jobs/NewJob.jsx#L101)

```jsx
            <div className="field"><label htmlFor="arguments">Arguments (optional)</label>
```

**Add above** (paste at the start of the found line)

```jsx
            <div className="field"><label htmlFor="max_minutes">Stop after (minutes, optional)</label>
              <input className="input" type="number" min="1" {...field('max_minutes')} placeholder="No limit" /></div>
```

## frontend/src/features/jobs/JobDetail.jsx

### 10. Show it on the job page

**Find** · [open line 58](../../../frontend/src/features/jobs/JobDetail.jsx#L58)

```jsx
        <dt>Python</dt><dd>{job.python_version}</dd>
```

**Add above** (paste at the start of the found line)

```jsx
        <dt>Time limit</dt><dd>{job.max_minutes ? job.max_minutes + ' min' : 'None'}</dd>
```

## How to explain it

The server cannot stop a process on another computer directly. The worker calls `/agent/jobs/{id}/control` regularly, and the answer `"stopped"` makes it end the training and upload the results.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: time limit; max runtime; auto stop; timeout; stop after minutes

<!-- made by _build/build.py, edits here are lost -->
