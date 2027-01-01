# Let the host mark an attempt as reviewed (new table)

[Index](../00%20INDEX.md) · F3 Workspace Isolation · Database · API · Backend · Frontend

A new table remembers which attempts the host has checked. Only the host of that node may do it.

## backend/models.py

### 1. Add the table

**Find** · [open line 390](../../../backend/models.py#L390)

```python
class NodeTelemetry(Base):
```

**Add above** (paste at the start of the found line)

```python
class ViolationReview(Base):
    """The host has looked at this blocked attempt."""
    __tablename__ = "violation_reviews"

    violation_id = Column(Integer, ForeignKey("workspace_violations.id"), primary_key=True, autoincrement=False)
    reviewed_at = Column(DateTime, default=datetime.utcnow, nullable=False)


```

## backend/routers/workspace.py

### 2. Import the table

**Find** · [open line 18](../../../backend/routers/workspace.py#L18)

```python
from models import Job, JobRun, Node, Rental, User, WorkspaceViolation
```

**Replace it with**

```python
from models import Job, JobRun, Node, Rental, User, ViolationReview, WorkspaceViolation
```

### 3. Send the state with each attempt

**Find** · [open line 94](../../../backend/routers/workspace.py#L94)

```python
    return {"max_violations": MAX_VIOLATIONS,
            "items": [_violation_out(v, n, j, user) for v, n, j in rows]}
```

**Replace it with**

```python
    done = {i for (i,) in db.query(ViolationReview.violation_id).filter(
        ViolationReview.violation_id.in_([v.id for v, _, _ in rows]))} if rows else set()
    return {"max_violations": MAX_VIOLATIONS,
            "items": [{**_violation_out(v, n, j, user), "reviewed": v.id in done} for v, n, j in rows]}


@router.post("/workspace/violations/{violation_id}/review", summary="Mark a blocked access on my node as reviewed")
def review_violation(violation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.get(WorkspaceViolation, violation_id)
    node = db.get(Node, row.node_id) if row else None
    if node is None or node.host_id != user.id:
        raise HTTPException(404, "Blocked access not found.")
    if not db.get(ViolationReview, violation_id):
        db.add(ViolationReview(violation_id=violation_id))
        db.commit()
    return {"id": violation_id, "reviewed": True}
```

## frontend/src/features/workspace/WorkspaceSecurity.jsx

### 4. Import api

**Find** · [open line 2](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L2)

```jsx
import { useAuth } from '../../core/auth'
```

**Add above** (paste at the start of the found line)

```jsx
import { api } from '../../core/api'
```

### 5. Add the click function

**Find** · [open line 17](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L17)

```jsx
  const { data, error, loading } = useFetch(`/workspace/violations${nodeId ? `?node_id=${nodeId}` : ''}`)
```

**Replace it with**

```jsx
  const { data, error, loading, reload } = useFetch(`/workspace/violations${nodeId ? `?node_id=${nodeId}` : ''}`)
  const [problem, setProblem] = useState('')
  const review = async (id) => {
    try {
      await api(`/workspace/violations/${id}/review`, { method: 'POST' })
      reload()
    } catch (e) { setProblem(e.message) }
  }
```

### 6. Show the button or the label

**Find** · [open line 78](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L78)

```jsx
                        {v.job_stopped && <div><span className="badge busy" style={{ marginTop: 6 }}>job stopped</span></div>}
```

**Add below** (paste at the start of the line **after** it)

```jsx
                        {v.reviewed ? <div><span className="badge ok" style={{ marginTop: 6 }}>Reviewed</span></div>
                          : v.as_host && <div><button className="btn btn-outline btn-sm" style={{ marginTop: 6 }} onClick={() => review(v.id)}>Mark reviewed</button></div>}
```

### 7. Show an error

**Find** · [open line 52](../../../frontend/src/features/workspace/WorkspaceSecurity.jsx#L52)

```jsx
          <Alert>{error}</Alert>
```

**Replace it with**

```jsx
          <Alert>{error || problem}</Alert>
```

## How to explain it

It is a separate table with the attempt's id as the key. The security record itself never changes, and nobody has to alter the old table.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: mark as reviewed; resolve violation; acknowledge; handled; dismiss attempt; new table; approve

<!-- made by _build/build.py, edits here are lost -->
