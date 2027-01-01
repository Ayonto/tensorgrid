# Filter the marketplace by host reliability

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · API · Backend · Frontend

A dropdown in the marketplace: any host, 90% or more, 95% or more. Hosts without finished sessions are hidden when a minimum is selected.

## backend/routers/nodes.py

### 1. Accept the new value

**Find** · [open line 91](../../../backend/routers/nodes.py#L91)

```python
    online_only: bool = Query(default=False, description="Only online nodes accepting rentals"),
```

**Add below** (paste at the start of the line **after** it)

```python
    min_reliability: float | None = Query(default=None, ge=0, le=100, description="Minimum host reliability in percent"),
```

### 2. Filter after the score is calculated

**Find** · [open line 105](../../../backend/routers/nodes.py#L105)

```python
    ready = available_node_ids(db, nodes)
    return [_serialize(n, reputation=rep.get(n.host_id), available=n.id in ready) for n in nodes]
```

**Replace it with**

```python
    if min_reliability is not None:
        nodes = [n for n in nodes if (rep[n.host_id][0] or 0) >= min_reliability]
    ready = available_node_ids(db, nodes)
    return [_serialize(n, reputation=rep.get(n.host_id), available=n.id in ready) for n in nodes]
```

## frontend/src/features/marketplace/Marketplace.jsx

### 3. Starting value

**Find** · [open line 16](../../../frontend/src/features/marketplace/Marketplace.jsx#L16)

```jsx
onlineOnly: false, sort: 'price_asc' }
```

**Replace it with**

```jsx
onlineOnly: false, minReliability: '', sort: 'price_asc' }
```

### 4. Send it

**Find** · [open line 73](../../../frontend/src/features/marketplace/Marketplace.jsx#L73)

```jsx
  if (f.onlineOnly) params.set('online_only', 'true')
```

**Add below** (paste at the start of the line **after** it)

```jsx
  if (f.minReliability) params.set('min_reliability', f.minReliability)
```

### 5. Draw the dropdown

**Find** · [open line 123](../../../frontend/src/features/marketplace/Marketplace.jsx#L123)

```jsx
          <div>
            <div className="section-title">Availability</div>
```

**Add above** (paste at the start of the found line)

```jsx
          <div>
            <div className="section-title">Host reliability</div>
            <select className="select" aria-label="Host reliability" value={f.minReliability} onChange={(e) => set('minReliability')(e.target.value)}>
              <option value="">Any host</option><option value="90">90% or more</option><option value="95">95% or more</option>
            </select>
          </div>
```

## How to explain it

The score is not a column. It is calculated from two counters, so the filter runs in Python after the database query.

---

Search words: minimum reliability; filter reliable hosts; only 95 percent; trusted hosts; reliability filter

<!-- made by _build/build.py, edits here are lost -->
