# Show only the last 24 hours or 7 days

[Index](../00%20INDEX.md) · F3 Workspace Isolation · API · Backend · Frontend

A new query value `days` for the API and a dropdown on the page.

## backend/routers/workspace.py

### 1. Import timedelta

**Find** · [open line 9](../../../backend/routers/workspace.py#L9)

```python
from datetime import datetime
```

**Replace it with**

```python
from datetime import datetime, timedelta
```

### 2. Accept the new value

**Find** · [open line 79](../../../backend/routers/workspace.py#L79)

```python
    job_id: int | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
```

**Add below** (paste at the start of the line **after** it)

```python
    days: int | None = Query(default=None, ge=1, le=365, description="Only the last N days"),
```

### 3. Use it in the query

**Find** · [open line 91](../../../backend/routers/workspace.py#L91)

```python
    if job_id is not None:
        query = query.filter(WorkspaceViolation.job_id == job_id)
```

**Add below** (paste at the start of the line **after** it)

```python
    if days is not None:
        query = query.filter(WorkspaceViolation.created_at >= datetime.utcnow() - timedelta(days=days))
```

## frontend/src/features/workspace/WorkspaceSecurity.jsx

### 4. Send the value

**Find** · [open line 17](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L17)

```jsx
  const { data, error, loading } = useFetch(`/workspace/violations${nodeId ? `?node_id=${nodeId}` : ''}`)
```

**Replace it with**

```jsx
  const [days, setDays] = useState('')
  const params = new URLSearchParams()
  if (nodeId) params.set('node_id', nodeId)
  if (days) params.set('days', days)
  const { data, error, loading } = useFetch(`/workspace/violations?${params}`)
```

### 5. Draw the dropdown

**Find** · [open line 28](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L28)

```jsx
          <p>Every job runs locked inside its own folder. These are the file accesses the sandbox blocked.</p></div>
```

**Add below** (paste at the start of the line **after** it)

```jsx
        <select className="select" style={{ width: 'auto' }} aria-label="Period" value={days} onChange={(e) => setDays(e.target.value)}>
          <option value="">All time</option><option value="1">Last 24 hours</option><option value="7">Last 7 days</option>
        </select>
```

---

Search words: date filter violations; last 24 hours; last 7 days; time range; since; recent attempts only

<!-- made by _build/build.py, edits here are lost -->
