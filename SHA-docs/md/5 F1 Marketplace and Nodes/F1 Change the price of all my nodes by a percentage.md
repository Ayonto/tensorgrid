# Change the price of all my nodes by a percentage

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend · Frontend

The host enters a percentage such as `-10` or `15`. All of their nodes change at once. Running rentals keep their locked rate.

## backend/schemas.py

### 1. Describe the input

**Find** · [open line 113](../../../backend/schemas.py#L113)

```python
# ───────────────────────── F8 · Jobs ─────────────────────────
```

**Add above** (paste at the start of the found line)

```python
class BulkPrice(BaseModel):
    percent: float = Field(ge=-90, le=500, description="-10 means 10% cheaper")


```

## backend/routers/nodes.py

### 2. Import it

**Find** · [open line 19](../../../backend/routers/nodes.py#L19)

```python
from schemas import NodeCreate, NodeOwner, NodePublic, NodeUpdate
```

**Replace it with**

```python
from schemas import BulkPrice, NodeCreate, NodeOwner, NodePublic, NodeUpdate
```

### 3. Add the endpoint

**Find** · [open line 136](../../../backend/routers/nodes.py#L136)

```python
def _own_node(node, host):
```

**Add above** (paste at the start of the found line)

```python
@router.post("/bulk-price", summary="Change the price of all my nodes by a percentage")
def bulk_price(payload: BulkPrice, db: Session = Depends(get_db), host: User = Depends(require_host)):
    nodes = db.query(Node).filter(Node.host_id == host.id, Node.status != "removed").with_for_update().all()
    for node in nodes:
        price = round(float(node.hourly_rate) * (1 + payload.percent / 100), 2)
        node.hourly_rate = min(max(price, 0.01), 100000)
    db.commit()
    return {"updated": len(nodes)}


```

## frontend/src/features/marketplace/MyNodes.jsx

### 4. Add the click function

**Find** · [open line 44](../../../frontend/src/features/marketplace/MyNodes.jsx#L44)

```jsx
  const list = nodes || []
```

**Add above** (paste at the start of the found line)

```jsx
  const changePrices = async () => {
    const percent = Number(window.prompt('Change all prices by how many percent? Example: -10 or 15', '-10') || 0)
    if (!percent) return
    setErr(null)
    try {
      const r = await api('/nodes/bulk-price', { method: 'POST', body: { percent } })
      setMsg(`Updated the price of ${r.updated} nodes.`)
      reload()
    } catch (e) {
      setErr(e.message)
    }
  }

```

### 5. Add the button

**Find** · [open line 52](../../../frontend/src/features/marketplace/MyNodes.jsx#L52)

```jsx
        <div className="actions"><DownloadAgent />
```

**Replace it with**

```jsx
        <div className="actions"><DownloadAgent /><button className="btn btn-outline" onClick={changePrices}>Change all prices</button>
```

---

Search words: bulk update; update many rows; increase price by percent; discount all nodes; mass update

<!-- made by _build/build.py, edits here are lost -->
