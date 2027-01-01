# Add a number filter (minimum system RAM)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend · Frontend

A new box in the left filter panel. The number goes to the API as `?min_ram=32`, and the database only returns GPUs with at least that much RAM.

## backend/routers/nodes.py

### 1. Accept the new value in the API

**Find** · [open line 89](../../../backend/routers/nodes.py#L89)

```python
    max_price: float | None = Query(default=None, gt=0, description="Max BDT/hr"),
```

**Add below** (paste at the start of the line **after** it)

```python
    min_ram: int | None = Query(default=None, ge=0, description="Minimum system RAM in GB"),
```

### 2. Use it in the database query

**Find** · [open line 97](../../../backend/routers/nodes.py#L97)

```python
    if max_price is not None:
```

**Add above** (paste at the start of the found line)

```python
    if min_ram is not None:
        query = query.filter(Node.system_ram_gb >= min_ram)
```

## frontend/src/features/marketplace/Marketplace.jsx

### 3. Give the filter an empty starting value

**Find** · [open line 16](../../../frontend/src/features/marketplace/Marketplace.jsx#L16)

```jsx
const DEFAULTS = { q: '', minVram: null, maxPrice: '', onlineOnly: false, sort: 'price_asc' }
```

**Replace it with**

```jsx
const DEFAULTS = { q: '', minVram: null, maxPrice: '', minRam: '', onlineOnly: false, sort: 'price_asc' }
```

### 4. Send it to the API

**Find** · [open line 73](../../../frontend/src/features/marketplace/Marketplace.jsx#L73)

```jsx
  if (f.onlineOnly) params.set('online_only', 'true')
```

**Add below** (paste at the start of the line **after** it)

```jsx
  if (Number(f.minRam) > 0) params.set('min_ram', f.minRam)
```

### 5. Draw the input box

**Find** · [open line 124](../../../frontend/src/features/marketplace/Marketplace.jsx#L124)

```jsx
            <div className="section-title">Availability</div>
```

**Add above** (paste at the start of the found line)

```jsx
            <div className="section-title">Min system RAM</div>
            <div className="input-group" style={{ marginBottom: 16 }}><span className="prefix">GB</span>
              <input type="number" min="1" placeholder="Any" value={f.minRam}
                onChange={(e) => set('minRam')(e.target.value)} aria-label="Minimum system RAM" />
            </div>
```

## Check it

Type `100` in the new box. Only GPUs with 100 GB RAM or more stay on the page.

## Change it for another question

CPU cores: use `min_cores` and `Node.cpu_cores >= min_cores`.

Maximum instead of minimum: use `<=` instead of `>=`.

Exact match: use `==`.

Free disk is in another table: `query.filter(Node.training_disk.has(NodeTrainingDisk.free_disk_gb >= min_disk))` and import `NodeTrainingDisk` from models.

## How to explain it

The filter runs in the database (`WHERE system_ram_gb >= ?`), not in the browser, so it stays fast with many nodes. `Query(ge=0)` makes FastAPI reject negative numbers with a 422 error.

---

Search words: add a filter; filter by RAM; filter by CPU cores; minimum RAM filter; new filter in marketplace; filter nodes by number

<!-- made by _build/build.py, edits here are lost -->
