# Show marketplace statistics (count, average, cheapest)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend · Frontend

Four number cards above the marketplace, calculated by the database.

## backend/routers/nodes.py

### 1. Add the endpoint (it must be above /{node_id})

**Find** · [open line 118](../../../backend/routers/nodes.py#L118)

```python
@router.get("/worker-agent.zip", summary="Download the worker with setup instructions")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/stats", summary="Marketplace totals")
def node_stats(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    total, cheapest, average, top_vram = (
        db.query(func.count(Node.id), func.min(Node.hourly_rate), func.avg(Node.hourly_rate), func.max(Node.vram_gb))
        .filter(Node.status.notin_(HIDDEN)).one())
    online = db.query(Node).filter(Node.status == "online").count()
    return {"total": total, "online": online, "cheapest": float(cheapest or 0),
            "average": round(float(average or 0), 2), "top_vram": top_vram or 0}


```

## frontend/src/features/marketplace/Marketplace.jsx

### 2. Load the numbers

**Find** · [open line 79](../../../frontend/src/features/marketplace/Marketplace.jsx#L79)

```jsx
  const available = ready?.length ?? 0
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const stats = useSnapshot(['/nodes/stats']).data?.[0]
```

### 3. Draw the cards

**Find** · [open line 95](../../../frontend/src/features/marketplace/Marketplace.jsx#L95)

```jsx
      <div className="sidebar-layout">
```

**Add above** (paste at the start of the found line)

```jsx
      {stats && (
        <div className="grid cols-4" style={{ marginBottom: 18 }}>
          <div className="kpi"><div className="label">Online / all nodes</div><div className="val">{stats.online} / {stats.total}</div></div>
          <div className="kpi"><div className="label">Cheapest</div><div className="val">{bdt(stats.cheapest)}</div></div>
          <div className="kpi"><div className="label">Average price</div><div className="val">{bdt(stats.average)}</div></div>
          <div className="kpi"><div className="label">Largest VRAM</div><div className="val">{stats.top_vram} GB</div></div>
        </div>
      )}
```

## Check it

The four cards appear above the list.

## How to explain it

`func.count`, `func.min` and `func.avg` become SQL COUNT, MIN and AVG, so the database calculates and only four numbers travel over the network.

---

Search words: statistics; total nodes; average price; dashboard cards; count; sum; min max; aggregate query; KPI

<!-- made by _build/build.py, edits here are lost -->
