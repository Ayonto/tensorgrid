# Record every status change (new table)

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · Database · API · Backend · Frontend

A new table gets one row each time a node changes, for example from online to offline. SQLAlchemy calls our function for every change, so no place in the code can be forgotten.

## backend/models.py

### 1. Import event

**Find** · [open line 23](../../../backend/models.py#L23)

```python
from sqlalchemy.orm import relationship
```

**Replace it with**

```python
from sqlalchemy import event
from sqlalchemy.orm import relationship
```

### 2. Add the table and the function

**Find** · [open line 408](../../../backend/models.py#L408)

```python
class DriveConnection(Base):
```

**Add above** (paste at the start of the found line)

```python
class NodeStatusChange(Base):
    """One row each time a node's status changes."""
    __tablename__ = "node_status_changes"

    id = Column(Integer, primary_key=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, index=True)
    old_status = Column(String(20), nullable=True)
    new_status = Column(String(20), nullable=False)
    changed_at = Column(DateTime, default=datetime.utcnow, nullable=False)


@event.listens_for(Node, "after_update")
def _log_status(mapper, connection, node):
    from sqlalchemy import inspect
    change = inspect(node).attrs.status.history
    if change.has_changes():
        connection.execute(NodeStatusChange.__table__.insert().values(
            node_id=node.id, old_status=change.deleted[0] if change.deleted else None,
            new_status=node.status, changed_at=datetime.utcnow()))


```

## backend/routers/telemetry.py

### 3. Import the table

**Find** · [open line 23](../../../backend/routers/telemetry.py#L23)

```python
from models import Job, JobLog, JobRun, Node, NodeTelemetry, Rental, User
```

**Replace it with**

```python
from models import Job, JobLog, JobRun, Node, NodeStatusChange, NodeTelemetry, Rental, User
```

### 4. Add the endpoint

**Find** · [open line 221](../../../backend/routers/telemetry.py#L221)

```python
@router.get("/telemetry/nodes/{node_id}", summary="One node: state, current values and recent history")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/telemetry/nodes/{node_id}/changes", summary="The last 20 status changes of my node")
def status_changes(node_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    node = db.get(Node, node_id)
    if node is None or node.host_id != host.id:
        raise HTTPException(404, "Node not found.")
    rows = (db.query(NodeStatusChange).filter_by(node_id=node_id)
            .order_by(NodeStatusChange.id.desc()).limit(20).all())
    return [{"id": r.id, "old": r.old_status, "new": r.new_status, "at": r.changed_at} for r in rows]


```

## frontend/src/features/telemetry/Telemetry.jsx

### 5. Load the changes

**Find** · [open line 111](../../../frontend/src/features/telemetry/Telemetry.jsx#L111)

```jsx
  const every = list.data?.report_every_seconds || 10
```

**Add above** (paste at the start of the found line)

```jsx
  const changes = useFetch(selected ? `/telemetry/nodes/${selected.id}/changes` : null)
```

### 6. Show them

**Find** · [open line 175](../../../frontend/src/features/telemetry/Telemetry.jsx#L175)

```jsx
              <Current node={node} now={now} />
```

**Add below** (paste at the start of the line **after** it)

```jsx
              <div className="card stack" style={{ gap: 8 }}>
                <div className="section-title" style={{ margin: 0 }}>Status changes</div>
                {changes.data?.length === 0 && <span className="muted">No changes recorded yet.</span>}
                {changes.data?.map((c) => (
                  <div key={c.id} className="between"><span>{c.old || 'new'} → <b>{c.new}</b></span><small className="muted">{ago(c.at, now)}</small></div>
                ))}
              </div>
```

## Check it

Stop `demo_data.py --live` for 40 seconds and reload the page. It shows "busy → offline".

## How to explain it

This is an event listener, similar to a database trigger. It runs in the same transaction, so a change and its log row are saved together or not at all.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: status history; log online offline; event log; when did the node go offline; audit; timeline; node events

<!-- made by _build/build.py, edits here are lost -->
