# Show the host all finished rentals and the income

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · API · Backend · Frontend

Hosts see only requests and active sessions today. This adds a table of finished rentals with the income per rental and in total.

## backend/routers/rentals.py

### 1. Add the endpoint

**Find** · [open line 184](../../../backend/routers/rentals.py#L184)

```python
@router.put("/host/nodes/{node_id}/pricing", summary="Set a node's rate (host) — future rentals only")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/host/history", response_model=list[RentalOut], summary="Finished rentals on my nodes (host)")
def host_history(db: Session = Depends(get_db), host: User = Depends(require_host)):
    rentals = (
        db.query(Rental).join(Node, Rental.node_id == Node.id)
        .filter(Node.host_id == host.id, Rental.status.in_(("completed", "interrupted", "cancelled")),
                Rental.started_at.isnot(None))
        .order_by(Rental.started_at.desc()).limit(50).all()
    )
    return [_serialize(r, db, for_host=True) for r in rentals]


```

## frontend/src/features/rentals/HostRentals.jsx

### 2. Import the status label

**Find** · [open line 5](../../../frontend/src/features/rentals/HostRentals.jsx#L5)

```jsx
import { Alert, Confirm, Empty, Loading, NodeStatus, Switch } from '../../core/ui'
```

**Replace it with**

```jsx
import { Alert, Confirm, Empty, Loading, NodeStatus, StatusBadge, Switch } from '../../core/ui'
```

### 3. Create the table

**Find** · [open line 117](../../../frontend/src/features/rentals/HostRentals.jsx#L117)

```jsx
export default function HostRentals() {
```

**Add above** (paste at the start of the found line)

```jsx
function History() {
  const { data } = useSnapshot(['/rentals/host/history'], 30000)
  const rows = data?.[0] || []
  const total = rows.reduce((sum, r) => sum + r.actual_cost, 0)
  return <section className="panel" style={{ marginTop: 18 }}>
    <div className="panel-head"><h3>Finished rentals</h3><span className="actions badge ok">{bdt(total)} earned</span></div>
    {data && !rows.length && <div className="panel-body muted">No finished rentals yet.</div>}
    {!!rows.length && <table className="table stack-table finance-table">
      <thead><tr><th>Researcher</th><th>Node</th><th>Started</th><th>Used</th><th>Earned</th><th>Status</th></tr></thead>
      <tbody>{rows.map(r => <tr key={r.id}>
        <td className="finance-main"><span className="t-main">{r.renter_name}</span><small className="muted">#{r.id}</small></td>
        <td data-label="Node">{r.node_gpu_model}</td>
        <td className="muted" data-label="Started">{dateTime(r.started_at)}</td>
        <td className="num" data-label="Used">{r.used_minutes} min</td>
        <td className="num" data-label="Earned">{bdt(r.actual_cost)}</td>
        <td data-label="Status"><StatusBadge status={r.status} /></td>
      </tr>)}</tbody>
    </table>}
  </section>
}

```

### 4. Show it under everything

**Find** · [open line 148](../../../frontend/src/features/rentals/HostRentals.jsx#L148)

```jsx
        active={active.filter(r => r.node_id === node.id)} onUpdate={update} />
    </div>}
```

**Add below** (paste at the start of the line **after** it)

```jsx
    {node && <History />}
```

## How to explain it

`/host/history` must be above `/{rental_id}` in the file. FastAPI takes the first path that fits, and "host" is not a number.

---

Search words: past sessions; host rental history; completed rentals host; income per node; earnings table; total earned; report

<!-- made by _build/build.py, edits here are lost -->
