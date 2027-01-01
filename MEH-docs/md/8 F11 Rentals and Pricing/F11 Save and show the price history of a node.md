# Save and show the price history of a node

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Database · API · Backend · Frontend

Each price change adds a row to a new table. The host sees the last changes under the price form.

## backend/models.py

### 1. Add the table

**Find** · [open line 242](../../../backend/models.py#L242)

```python
class Rental(Base):
```

**Add above** (paste at the start of the found line)

```python
class PriceChange(Base):
    """One row each time a host changes a node's price."""
    __tablename__ = "price_changes"

    id = Column(Integer, primary_key=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, index=True)
    old_rate = Column(Numeric(12, 2), nullable=False)
    new_rate = Column(Numeric(12, 2), nullable=False)
    changed_at = Column(DateTime, default=datetime.utcnow, nullable=False)


```

## backend/routers/rentals.py

### 2. Import the table

**Find** · [open line 16](../../../backend/routers/rentals.py#L16)

```python
from models import Node, NodeBookingPolicy, Rental, RentalNotice, RentalQueue, User
```

**Replace it with**

```python
from models import Node, NodeBookingPolicy, PriceChange, Rental, RentalNotice, RentalQueue, User
```

### 3. Save a row when the price really changes

**Find** · [open line 192](../../../backend/routers/rentals.py#L192)

```python
    if payload.hourly_rate is not None:
        node.hourly_rate = payload.hourly_rate
```

**Replace it with**

```python
    if payload.hourly_rate is not None:
        if payload.hourly_rate != node.hourly_rate:
            db.add(PriceChange(node_id=node.id, old_rate=node.hourly_rate, new_rate=payload.hourly_rate))
        node.hourly_rate = payload.hourly_rate
```

### 4. Add the endpoint

**Find** · [open line 184](../../../backend/routers/rentals.py#L184)

```python
@router.put("/host/nodes/{node_id}/pricing", summary="Set a node's rate (host) — future rentals only")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/host/nodes/{node_id}/prices", summary="The last 10 price changes of my node")
def price_history(node_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    node = db.get(Node, node_id)
    if node is None or node.host_id != host.id:
        raise HTTPException(404, "Node not found.")
    rows = db.query(PriceChange).filter_by(node_id=node_id).order_by(PriceChange.id.desc()).limit(10).all()
    return [{"id": r.id, "old": float(r.old_rate), "new": float(r.new_rate), "at": r.changed_at} for r in rows]


```

## frontend/src/features/rentals/HostRentals.jsx

### 5. Create the list

**Find** · [open line 51](../../../frontend/src/features/rentals/HostRentals.jsx#L51)

```jsx
function Sessions({ node, requests, active, onUpdate }) {
```

**Add above** (paste at the start of the found line)

```jsx
function PriceHistory({ nodeId }) {
  const { data } = useSnapshot(['/rentals/host/nodes/' + nodeId + '/prices'], 0)
  const rows = data?.[0] || []
  return <div className="stack" style={{ gap: 6 }}>
    <div className="section-title" style={{ margin: 0 }}>Price history</div>
    {data && !rows.length && <span className="muted">No changes yet.</span>}
    {rows.map(r => <div key={r.id} className="between">
      <span className="num">{bdt(r.old)} → <b>{bdt(r.new)}</b></span><small className="muted">{dateTime(r.at)}</small></div>)}
  </div>
}

```

### 6. Show it under the form

**Find** · [open line 46](../../../frontend/src/features/rentals/HostRentals.jsx#L46)

```jsx
    {!node.accept_new_rentals && <div className="help">This node is closed to new rentals.{' '}
```

**Add above** (paste at the start of the found line)

```jsx
    <PriceHistory nodeId={node.id} />
```

## Change it for another question

The host can also change the price on the Edit page (`update_node` in `routers/nodes.py`). Add the same two lines there, before `setattr`.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: price history; old prices; price changes; price log; when was the price changed; price trend

<!-- made by _build/build.py, edits here are lost -->
