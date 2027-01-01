# Add a minimum price (price range)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend · Frontend

Together with the existing maximum price, this gives a price range.

## backend/routers/nodes.py

### 1. Accept the new value in the API

**Find** · [open line 89](../../../backend/routers/nodes.py#L89)

```python
    max_price: float | None = Query(default=None, gt=0, description="Max BDT/hr"),
```

**Add above** (paste at the start of the found line)

```python
    min_price: float | None = Query(default=None, ge=0, description="Min BDT/hr"),
```

### 2. Check the range and use it in the query

**Find** · [open line 97](../../../backend/routers/nodes.py#L97)

```python
    if max_price is not None:
```

**Add above** (paste at the start of the found line)

```python
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=422, detail="Minimum price cannot be more than maximum price.")
    if min_price is not None:
        query = query.filter(Node.hourly_rate >= min_price)
```

## frontend/src/features/marketplace/Marketplace.jsx

### 3. Starting value

**Find** · [open line 16](../../../frontend/src/features/marketplace/Marketplace.jsx#L16)

```jsx
const DEFAULTS = { q: '', minVram: null, maxPrice: '', onlineOnly: false, sort: 'price_asc' }
```

**Replace it with**

```jsx
const DEFAULTS = { q: '', minVram: null, minPrice: '', maxPrice: '', onlineOnly: false, sort: 'price_asc' }
```

### 4. Send it to the API

**Find** · [open line 73](../../../frontend/src/features/marketplace/Marketplace.jsx#L73)

```jsx
  if (f.onlineOnly) params.set('online_only', 'true')
```

**Add below** (paste at the start of the line **after** it)

```jsx
  if (Number(f.minPrice) > 0) params.set('min_price', f.minPrice)
```

### 5. Draw the input box

**Find** · [open line 117](../../../frontend/src/features/marketplace/Marketplace.jsx#L117)

```jsx
            <div className="section-title">Max price / hr</div>
```

**Add above** (paste at the start of the found line)

```jsx
            <div className="section-title">Min price / hr</div>
            <div className="input-group" style={{ marginBottom: 16 }}><span className="prefix">৳</span>
              <input type="number" min="0" placeholder="Any" value={f.minPrice}
                onChange={(e) => set('minPrice')(e.target.value)} aria-label="Minimum price per hour" />
            </div>
```

## Check it

Type `100`. Only GPUs that cost ৳100 or more stay. A minimum above the maximum shows a red message.

---

Search words: price range; minimum price; min price filter; between two prices

<!-- made by _build/build.py, edits here are lost -->
