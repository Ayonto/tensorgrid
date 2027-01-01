# Add a new API endpoint (path, query and body values)

[Index](../00%20INDEX.md) · Any feature · API · Backend

The three ways to receive data in FastAPI, in two small endpoints you can copy and change. Here: compare a GPU's price for a number of hours.

## backend/schemas.py

### 1. Describe the body of the POST request

**Find** · [open line 113](../../../backend/schemas.py#L113)

```python
# ───────────────────────── F8 · Jobs ─────────────────────────
```

**Add above** (paste at the start of the found line)

```python
class CostRequest(BaseModel):
    hours: int = Field(ge=1, le=1000)
    coupon: str | None = Field(default=None, max_length=20)


```

## backend/routers/nodes.py

### 2. Import the schema

**Find** · [open line 19](../../../backend/routers/nodes.py#L19)

```python
from schemas import NodeCreate, NodeOwner, NodePublic, NodeUpdate
```

**Replace it with**

```python
from schemas import CostRequest, NodeCreate, NodeOwner, NodePublic, NodeUpdate
```

### 3. Add the endpoints

**Find** · [open line 162](../../../backend/routers/nodes.py#L162)

```python
@router.get("/{node_id}", response_model=NodePublic, summary="Node detail")
```

**Add above** (paste at the start of the found line)

```python
# GET /nodes/5/cost?hours=3     node_id comes from the path, hours from the query
@router.get("/{node_id}/cost", summary="Price for some hours")
def node_cost(node_id: int, hours: int = Query(default=1, ge=1), db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    node = db.get(Node, node_id)
    if node is None or node.status in HIDDEN:
        raise HTTPException(status_code=404, detail="Node not found.")
    return {"node_id": node.id, "hours": hours, "total": float(node.hourly_rate) * hours}


# POST /nodes/5/cost     with JSON body {"hours": 3, "coupon": "SAVE10"}
@router.post("/{node_id}/cost", summary="Price with a coupon")
def node_cost_with_coupon(node_id: int, payload: CostRequest, db: Session = Depends(get_db),
                          user: User = Depends(get_current_user)):
    result = node_cost(node_id, payload.hours, db, user)
    if payload.coupon and payload.coupon.upper() != "SAVE10":
        raise HTTPException(status_code=400, detail="This coupon is not valid.")
    if payload.coupon:
        result["total"] = round(result["total"] * 0.9, 2)
    return result


```

## Check it

Open http://localhost:8000/docs, find the endpoint, press "Try it out". Enter your session token under Authorize (the guide page "Test the API" shows how).

## How to explain it

`Depends(get_db)` gives the function a database session. `Depends(get_current_user)` refuses anyone who is not signed in. Status codes: 200 OK, 201 created, 400 wrong request, 401 not signed in, 403 not allowed, 404 not found, 409 conflict, 422 wrong input.

---

Search words: create api; new route; new endpoint; GET request; POST request; path parameter; query parameter; request body; make an API

<!-- made by _build/build.py, edits here are lost -->
