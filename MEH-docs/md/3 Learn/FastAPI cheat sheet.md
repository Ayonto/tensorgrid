# FastAPI cheat sheet

[Index](../00%20INDEX.md) · Learn

```python
@router.get("/{node_id}/cost", summary="Text for Swagger")     # method and address
def node_cost(
    node_id: int,                                              # from the address
    hours: int = Query(default=1, ge=1, le=100),               # from ?hours=3
    db: Session = Depends(get_db),                             # database
    user: User = Depends(get_current_user),                    # who is signed in
):
    node = db.get(Node, node_id)
    if node is None:
        raise HTTPException(status_code=404, detail="Node not found.")
    return {"total": float(node.hourly_rate) * hours}          # becomes JSON
```

| Need | Code |
|---|---|
| JSON body | `payload: NodeCreate` (a class from `schemas.py`) |
| all values as a dict | `payload.model_dump()` |
| only the values that were sent | `payload.model_dump(exclude_unset=True)` |
| any signed-in user | `user: User = Depends(get_current_user)` |
| only hosts / only admins | `Depends(require_host)` / `Depends(require_admin)` |
| stop with an error | `raise HTTPException(409, "Text for the user")` |
| answer 201 | `@router.post("", status_code=201)` |
| fix the shape of the answer | `response_model=NodePublic` |
| new router file | `router = APIRouter(prefix="/notes", tags=["Notes"])`, and in `main.py` `app.include_router(notes.router)` |

**Order matters.** `/nodes/stats` must be written above `/nodes/{node_id}`. Otherwise FastAPI reads "stats" as an id and answers 422.

**`response_model` removes unknown fields.** If a new field does not reach the browser, add it to the schema too.

---

Search words: fastapi python backend router decorator depends query path body response status code httpexception

<!-- made by _build/build.py, edits here are lost -->
