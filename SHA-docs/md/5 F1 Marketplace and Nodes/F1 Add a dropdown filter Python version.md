# Add a dropdown filter (Python version)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend · Frontend

A dropdown that shows only GPUs whose host offers the chosen Python version. `python_versions` is a list stored as JSON, so it is checked in Python after the query.

## backend/routers/nodes.py

### 1. Accept the new value in the API

**Find** · [open line 89](../../../backend/routers/nodes.py#L89)

```python
    max_price: float | None = Query(default=None, gt=0, description="Max BDT/hr"),
```

**Add below** (paste at the start of the line **after** it)

```python
    python: str | None = Query(default=None, pattern=r"^3\.\d{1,2}$", description="Offered Python version"),
```

### 2. Keep only matching nodes

**Find** · [open line 103](../../../backend/routers/nodes.py#L103)

```python
    nodes = query.order_by(SORTS[sort], Node.id.asc()).all()
```

**Add below** (paste at the start of the line **after** it)

```python
    if python:
        nodes = [n for n in nodes if python in (n.python_versions or [])]
```

## frontend/src/features/marketplace/Marketplace.jsx

### 3. Give the filter an empty starting value

**Find** · [open line 16](../../../frontend/src/features/marketplace/Marketplace.jsx#L16)

```jsx
const DEFAULTS = { q: '', minVram: null, maxPrice: '', onlineOnly: false, sort: 'price_asc' }
```

**Replace it with**

```jsx
const DEFAULTS = { q: '', minVram: null, maxPrice: '', python: '', onlineOnly: false, sort: 'price_asc' }
```

### 4. Send it to the API

**Find** · [open line 73](../../../frontend/src/features/marketplace/Marketplace.jsx#L73)

```jsx
  if (f.onlineOnly) params.set('online_only', 'true')
```

**Add below** (paste at the start of the line **after** it)

```jsx
  if (f.python) params.set('python', f.python)
```

### 5. Draw the dropdown

**Find** · [open line 124](../../../frontend/src/features/marketplace/Marketplace.jsx#L124)

```jsx
            <div className="section-title">Availability</div>
```

**Add above** (paste at the start of the found line)

```jsx
            <div className="section-title">Python version</div>
            <select className="select" style={{ marginBottom: 16 }} value={f.python} aria-label="Python version"
              onChange={(e) => set('python')(e.target.value)}>
              <option value="">Any</option>
              {['3.9', '3.10', '3.11', '3.12', '3.13'].map((v) => <option key={v} value={v}>{v}</option>)}
            </select>
```

## Check it

Choose `3.9`. Only the Tesla T4 stays (practice data).

## How to explain it

JSON columns are awkward to search in SQL and work differently in SQLite and TiDB, so I filter the small result list in Python.

---

Search words: filter by python version; dropdown filter; select filter; filter by a list field; filter by JSON column

<!-- made by _build/build.py, edits here are lost -->
