# Limit how many nodes a host can register

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Backend

A host with 5 listed nodes gets a clear error when adding another one.

## backend/routers/nodes.py

### 1. Choose the limit

**Find** · [open line 24](../../../backend/routers/nodes.py#L24)

```python
HIDDEN = ("flagged", "removed")   # flagged by an admin / removed by its host
```

**Add above** (paste at the start of the found line)

```python
MAX_NODES_PER_HOST = 5
```

### 2. Check before saving

**Find** · [open line 174](../../../backend/routers/nodes.py#L174)

```python
    node = Node(
```

**Add above** (paste at the start of the found line)

```python
    listed = db.query(Node).filter(Node.host_id == host.id, Node.status != "removed").count()
    if listed >= MAX_NODES_PER_HOST:
        raise HTTPException(status_code=409, detail=f"You can list at most {MAX_NODES_PER_HOST} nodes.")
```

## Check it

Register nodes until the red message appears. The frontend shows API errors by itself.

## Change it for another question

Prevent the same GPU twice: `if db.query(Node).filter_by(host_id=host.id, gpu_model=payload.gpu_model).filter(Node.status != "removed").first(): raise HTTPException(409, "You already listed this GPU.")`

---

Search words: limit number of nodes; maximum 5 nodes per host; restrict; prevent duplicate node; count before insert

<!-- made by _build/build.py, edits here are lost -->
