# Add a "New key" button (replace the worker key)

[Index](../00%20INDEX.md) · F12 Hardware Verification · API · Backend · Frontend

If a worker key leaks, the host can replace it. The old key stops working immediately. It is refused during an active rental, because that would cut off the running worker.

## backend/routers/nodes.py

### 1. Add the endpoint

**Find** · [open line 162](../../../backend/routers/nodes.py#L162)

```python
@router.get("/{node_id}", response_model=NodePublic, summary="Node detail")
```

**Add above** (paste at the start of the found line)

```python
@router.post("/{node_id}/key", response_model=NodeOwner, summary="Replace the worker agent key")
def new_key(node_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    node = _own_node(lock_node(db, node_id), host)
    if db.query(Rental).filter_by(node_id=node.id, status="active").first():
        raise HTTPException(status_code=409, detail="Wait until the active rental ends before replacing the key.")
    node.agent_api_key = "tg_live_" + secrets.token_hex(8)
    db.commit()
    db.refresh(node)
    return _serialize(node, with_key=True)


```

## frontend/src/features/marketplace/MyNodes.jsx

### 2. Add the click function

**Find** · [open line 44](../../../frontend/src/features/marketplace/MyNodes.jsx#L44)

```jsx
  const list = nodes || []
```

**Add above** (paste at the start of the found line)

```jsx
  const newKey = async (n) => {
    if (!window.confirm(`Replace the key of ${n.gpu_model}? The old key stops working.`)) return
    setErr(null)
    try {
      await api(`/nodes/${n.id}/key`, { method: 'POST' })
      setMsg('New key created. Copy it to the worker.')
      reload()
    } catch (e) {
      setErr(e.message)
    }
  }

```

### 3. Add the button

**Find** · [open line 95](../../../frontend/src/features/marketplace/MyNodes.jsx#L95)

```jsx
                      <button className="btn btn-ghost btn-sm" onClick={() => setRemoving(n)}>Remove</button>
```

**Add above** (paste at the start of the found line)

```jsx
                      <button className="btn btn-ghost btn-sm" onClick={() => newKey(n)}>New key</button>
```

## How to explain it

`secrets.token_hex` gives random text that cannot be guessed. Normal `random` must not be used for keys.

---

Search words: regenerate API key; reset key; rotate key; new endpoint with button; generate random key

<!-- made by _build/build.py, edits here are lost -->
