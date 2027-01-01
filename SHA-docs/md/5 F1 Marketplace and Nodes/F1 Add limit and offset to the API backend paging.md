# Add limit and offset to the API (backend paging)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend

`GET /nodes?limit=5&offset=10` returns 5 nodes and skips the first 10. Without the new values everything works as before.

## backend/routers/nodes.py

### 1. Accept limit and offset

**Find** · [open line 89](../../../backend/routers/nodes.py#L89)

```python
    max_price: float | None = Query(default=None, gt=0, description="Max BDT/hr"),
```

**Add below** (paste at the start of the line **after** it)

```python
    limit: int | None = Query(default=None, ge=1, le=100, description="How many nodes to return"),
    offset: int = Query(default=0, ge=0, description="How many nodes to skip"),
```

### 2. Use them in the query

**Find** · [open line 103](../../../backend/routers/nodes.py#L103)

```python
    nodes = query.order_by(SORTS[sort], Node.id.asc()).all()
```

**Replace it with**

```python
    query = query.order_by(SORTS[sort], Node.id.asc())
    if limit is not None:
        query = query.limit(limit).offset(offset)
    nodes = query.all()
```

## Check it

Open http://localhost:8000/docs → GET /nodes → Try it out.

## How to explain it

An `ORDER BY` with a unique last column (`Node.id`) is needed for paging. Without it the same row could appear on two pages.

---

Search words: backend pagination; limit offset; paging in API; return only 10 results

<!-- made by _build/build.py, edits here are lost -->
