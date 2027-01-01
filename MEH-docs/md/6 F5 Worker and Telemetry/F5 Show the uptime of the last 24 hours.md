# Show the uptime of the last 24 hours

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · API · Backend · Frontend

Counts how many 10-second reports arrived in the last 24 hours and compares that with how many were possible.

## backend/routers/telemetry.py

### 1. Calculate it

**Find** · [open line 55](../../../backend/routers/telemetry.py#L55)

```python
def _timing() -> dict:
```

**Add above** (paste at the start of the found line)

```python
def uptime(db: Session, node: Node, now: datetime) -> float | None:
    """Percent of the last 24 hours (or since registration) with reports."""
    start = max(now - timedelta(hours=24), node.created_at or now)
    slots = {int((at - start).total_seconds() // 60) for (at,) in db.query(NodeTelemetry.reported_at).filter(
        NodeTelemetry.node_id == node.id, NodeTelemetry.reported_at >= start)}
    minutes = int((now - start).total_seconds() // 60) + 1
    return round(min(100, 100 * len(slots) / minutes), 1) if slots else 0


```

### 2. Send it with each node

**Find** · [open line 51](../../../backend/routers/telemetry.py#L51)

```python
        "last_report_at": latest.reported_at if latest else None, "latest": _sample(latest),
```

**Replace it with**

```python
        "last_report_at": latest.reported_at if latest else None, "latest": _sample(latest),
        "uptime_pct": uptime(db, node, datetime.utcnow()),
```

## frontend/src/features/telemetry/Telemetry.jsx

### 3. Show it

**Find** · [open line 88](../../../frontend/src/features/telemetry/Telemetry.jsx#L88)

```jsx
              <div className="between"><span className="muted">Last report</span><b>{ago(node.last_report_at, now)}</b></div>
```

**Add below** (paste at the start of the line **after** it)

```jsx
              <div className="between"><span className="muted">Uptime (24 h)</span><b className="num">{node.uptime_pct}%</b></div>
```

## How to explain it

It counts minutes with at least one report. One lost report does not change the result, and two reports in the same minute count once.

---

Search words: uptime percentage; availability; how long online; downtime; service level

<!-- made by _build/build.py, edits here are lost -->
