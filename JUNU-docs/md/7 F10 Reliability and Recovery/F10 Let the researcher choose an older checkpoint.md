# Let the researcher choose an older checkpoint

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · API · Backend · Frontend

The page always uses the latest checkpoint. A dropdown now lists all saved checkpoints, and the server checks the selected one in Drive.

## backend/routers/jobs.py

### 1. Let the check look for one selected checkpoint

**Find** · [open line 309](../../../backend/routers/jobs.py#L309)

```python
def _checkpoint(db, user, job):
```

**Replace it with**

```python
def _checkpoint(db, user, job, wanted=None):
```

### 2. Skip the others

**Find** · [open line 326](../../../backend/routers/jobs.py#L326)

```python
        for output in outputs:
            try:
```

**Replace it with**

```python
        for output in outputs:
            if wanted is not None and output.id != wanted:
                continue
            try:
```

### 3. Send the list to the page

**Find** · [open line 353](../../../backend/routers/jobs.py#L353)

```python
    return {"checkpoint": output.path, "checkpoint_id": output.id, "saved_at": output.created_at, "rentals": options}
```

**Replace it with**

```python
    saved = (db.query(JobOutput).filter_by(job_id=job.id, kind="checkpoint").filter(JobOutput.size_bytes > 0)
             .order_by(JobOutput.created_at.desc(), JobOutput.id.desc()).limit(50).all())
    return {"checkpoint": output.path, "checkpoint_id": output.id, "saved_at": output.created_at, "rentals": options,
            "checkpoints": [{"id": o.id, "path": o.path} for o in saved]}
```

### 4. Use the selected one

**Find** · [open line 364](../../../backend/routers/jobs.py#L364)

```python
    output = _checkpoint(db, user, source)
    if not output or output.id != checkpoint_id:
```

**Replace it with**

```python
    output = _checkpoint(db, user, source, wanted=checkpoint_id)
    if not output:
```

## frontend/src/features/jobs/JobDetail.jsx

### 5. Remember the choice

**Find** · [open line 76](../../../frontend/src/features/jobs/JobDetail.jsx#L76)

```jsx
  const [pending, setPending] = useState(false)
  const navigate = useNavigate()
  async function resume(rental) {
```

**Replace it with**

```jsx
  const [pending, setPending] = useState(false)
  const [chosen, setChosen] = useState('')
  const navigate = useNavigate()
  async function resume(rental) {
```

### 6. Send it

**Find** · [open line 83](../../../frontend/src/features/jobs/JobDetail.jsx#L83)

```jsx
checkpoint_id: info.checkpoint_id })
```

**Replace it with**

```jsx
checkpoint_id: chosen || info.checkpoint_id })
```

### 7. Draw the dropdown

**Find** · [open line 108](../../../frontend/src/features/jobs/JobDetail.jsx#L108)

```jsx
        <code>{info.checkpoint}</code>
```

**Add below** (paste at the start of the line **after** it)

```jsx
        {info.checkpoints?.length > 1 && <div className="field"><label htmlFor="checkpoint">Resume from</label>
          <select className="select" id="checkpoint" value={chosen || info.checkpoint_id} onChange={e => setChosen(e.target.value)}>
            {info.checkpoints.map(c => <option key={c.id} value={c.id}>{c.path}</option>)}
          </select></div>}
```

## How to explain it

The checkpoint id comes from the browser, so the server checks it again: it must belong to this job, and the file must still be in Drive with the same size.

---

Search words: select checkpoint; older checkpoint; choose epoch; previous version; resume from; list of checkpoints; dropdown

<!-- made by _build/build.py, edits here are lost -->
