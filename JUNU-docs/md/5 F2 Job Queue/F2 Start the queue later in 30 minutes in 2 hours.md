# Start the queue later (in 30 minutes, in 2 hours)

[Index](../00%20INDEX.md) · F2 Job Queue · Database · API · Backend · Frontend

A new dropdown delays the automatic start. The server saves the time and gives no job to the worker before it.

## backend/models.py

### 1. Add the column

**Find** · [open line 307](../../../backend/models.py#L307)

```python
    min_remaining_minutes = Column(Integer, nullable=False, default=0)
```

**Add below** (paste at the start of the line **after** it)

```python
    start_after = Column(DateTime, nullable=True)
```

### 2. Add it to the existing table

**Run in a terminal.** The script says which database it will change, then asks you.

```powershell
cd G:\Tensorgrid\backend
python ..\JUNU-docs\templates\add_column.py rental_queues start_after DATETIME
```

## backend/schemas.py

### 3. Accept the delay

**Find** · [open line 119](../../../backend/schemas.py#L119)

```python
    min_remaining_minutes: int | None = Field(default=None, ge=0, le=1440)
```

**Add below** (paste at the start of the line **after** it)

```python
    start_in_minutes: int | None = Field(default=None, ge=0, le=1440)
```

## backend/routers/jobs.py

### 4. Import timedelta

**Find** · [open line 6](../../../backend/routers/jobs.py#L6)

```python
from datetime import datetime
```

**Replace it with**

```python
from datetime import datetime, timedelta
```

### 5. Turn minutes into a time

**Find** · [open line 145](../../../backend/routers/jobs.py#L145)

```python
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(options, field, value)
```

**Replace it with**

```python
    changes = payload.model_dump(exclude_unset=True)
    delay = changes.pop("start_in_minutes", None)
    if delay is not None:
        options.start_after = datetime.utcnow() + timedelta(minutes=delay) if delay else None
    for field, value in changes.items():
        setattr(options, field, value)
```

### 6. Send it to the page

**Find** · [open line 124](../../../backend/routers/jobs.py#L124)

```python
        "min_remaining_minutes": options.min_remaining_minutes if options else 0,
```

**Add below** (paste at the start of the line **after** it)

```python
        "start_after": options.start_after if options and options.start_after and options.start_after > now else None,
```

## backend/routers/telemetry.py

### 7. Give no job to the worker before that time

**Find** · [open line 106](../../../backend/routers/telemetry.py#L106)

```python
    if options and options.paused:
```

**Replace it with**

```python
    if options and (options.paused or (options.start_after and options.start_after > datetime.utcnow())):
```

## frontend/src/features/jobs/JobQueue.jsx

### 8. Draw the dropdown

**Find** · [open line 109](../../../frontend/src/features/jobs/JobQueue.jsx#L109)

```jsx
        <div>
          <label htmlFor="queue-minimum">Minimum time to start a job</label>
```

**Add above** (paste at the start of the found line)

```jsx
        <div>
          <label htmlFor="queue-delay">Start the next job</label>
          <select id="queue-delay" className="select" disabled={blocked} value=""
            onChange={e => settings({ start_in_minutes: Number(e.target.value) })}>
            <option value="" disabled>{queue.start_after ? 'After ' + dateTime(queue.start_after) : 'As soon as possible'}</option>
            <option value="0">As soon as possible</option><option value="30">In 30 minutes</option>
            <option value="60">In 1 hour</option><option value="120">In 2 hours</option>
          </select>
          <div className="help">{queue.start_after ? 'Waiting. Billing continues.' : 'No delay.'}</div>
        </div>
```

## How to explain it

Nothing has to wake up at that time. The worker asks for a job again and again, and the server simply answers "no job" until the time has passed.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: schedule queue; start at a time; delay; start later; timer; run at night; postpone; new column

<!-- made by _build/build.py, edits here are lost -->
