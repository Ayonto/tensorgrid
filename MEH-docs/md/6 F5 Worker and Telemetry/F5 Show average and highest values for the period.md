# Show average and highest values for the period

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · API · Backend · Frontend

The database calculates the average and the maximum with AVG and MAX. Four number cards show them.

## backend/routers/telemetry.py

### 1. Import func

**Find** · [open line 14](../../../backend/routers/telemetry.py#L14)

```python
from sqlalchemy.exc import IntegrityError
```

**Add above** (paste at the start of the found line)

```python
from sqlalchemy import func
```

### 2. Calculate the numbers

**Find** · [open line 231](../../../backend/routers/telemetry.py#L231)

```python
    step = max(1, -(-len(rows) // MAX_POINTS))
```

**Add above** (paste at the start of the found line)

```python
    avg_gpu, max_gpu, avg_temp, max_temp, reports = db.query(
        func.avg(NodeTelemetry.gpu_util_pct), func.max(NodeTelemetry.gpu_util_pct),
        func.avg(NodeTelemetry.gpu_temp_c), func.max(NodeTelemetry.gpu_temp_c), func.count(NodeTelemetry.id),
    ).filter(NodeTelemetry.node_id == node.id, NodeTelemetry.reported_at >= since).one()
    stats = {"avg_gpu": round(avg_gpu, 1), "max_gpu": max_gpu, "avg_temp": round(avg_temp, 1),
             "max_temp": max_temp, "reports": reports} if reports else None
```

### 3. Send them

**Find** · [open line 238](../../../backend/routers/telemetry.py#L238)

```python
    return {**_timing(), "node": data, "minutes": minutes, "history": [_sample(t) for t in points]}
```

**Replace it with**

```python
    return {**_timing(), "node": data, "minutes": minutes, "stats": stats, "history": [_sample(t) for t in points]}
```

## frontend/src/features/telemetry/Telemetry.jsx

### 4. Read the numbers

**Find** · [open line 127](../../../frontend/src/features/telemetry/Telemetry.jsx#L127)

```jsx
  const history = (fresh ? detail.data.history : []).map((p) => ({ ...p, t: toDate(p.at) }))
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const stats = fresh ? detail.data.stats : null
```

### 5. Draw the cards

**Find** · [open line 166](../../../frontend/src/features/telemetry/Telemetry.jsx#L166)

```jsx
              <div className="panel-body grid cols-2">
```

**Add above** (paste at the start of the found line)

```jsx
              {stats && (
                <div className="panel-body grid cols-4">
                  <div className="kpi"><div className="label">Average GPU</div><div className="val">{stats.avg_gpu}%</div></div>
                  <div className="kpi"><div className="label">Highest GPU</div><div className="val">{Math.round(stats.max_gpu)}%</div></div>
                  <div className="kpi"><div className="label">Average temp</div><div className="val">{stats.avg_temp}°C</div></div>
                  <div className="kpi"><div className="label">Highest temp</div><div className="val">{Math.round(stats.max_temp)}°C</div></div>
                </div>
              )}
```

---

Search words: average temperature; maximum gpu usage; peak; statistics; min max avg; aggregate; kpi

<!-- made by _build/build.py, edits here are lost -->
