# Check all my nodes with one button

[Index](../00%20INDEX.md) · F12 Hardware Verification · API · Backend · Frontend

Asks for a fresh report from each node of the host. Each node stays closed for new rentals until its worker reports again.

## backend/routers/nodes.py

### 1. Add the endpoint

**Find** · [open line 154](../../../backend/routers/nodes.py#L154)

```python
@router.post("/{node_id}/verification", summary="Require a fresh worker report to verify this node")
```

**Add above** (paste at the start of the found line)

```python
@router.post("/verification", summary="Require fresh worker reports from all my nodes")
def reverify_all(db: Session = Depends(get_db), host: User = Depends(require_host)):
    ids = [i for (i,) in db.query(Node.id).filter(Node.host_id == host.id, Node.status != "removed").order_by(Node.id)]
    for node_id in ids:
        request_check(db, lock_node(db, node_id))
    db.commit()
    return {"requested": len(ids)}


```

## frontend/src/features/marketplace/MyNodes.jsx

### 2. Add the click function

**Find** · [open line 44](../../../frontend/src/features/marketplace/MyNodes.jsx#L44)

```jsx
  const list = nodes || []
```

**Add above** (paste at the start of the found line)

```jsx
  const verifyAll = async () => {
    setErr(null)
    try {
      const r = await api('/nodes/verification', { method: 'POST' })
      setMsg(`New hardware check requested for ${r.requested} nodes.`)
      reload()
    } catch (e) { setErr(e.message) }
  }

```

### 3. Add the button

**Find** · [open line 52](../../../frontend/src/features/marketplace/MyNodes.jsx#L52)

```jsx
        <div className="actions"><DownloadAgent />
```

**Replace it with**

```jsx
        <div className="actions"><button className="btn btn-outline" onClick={verifyAll}>Re-verify all</button><DownloadAgent />
```

## Check it

Practice nodes have no real worker, so they stay "Pending" afterwards. Start again with `demo_data.py --fresh --live`.

## How to explain it

Active rentals continue. The check only decides about new rentals.

---

Search words: re-verify all; check all nodes; bulk action; verify everything; one button for all

<!-- made by _build/build.py, edits here are lost -->
