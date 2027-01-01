# Save favourite GPUs (new table, API and button)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Database · API · Backend · Frontend

A heart button on each card, stored in a new table, plus a "Favourites only" switch.

## backend/models.py

### 1. Create the table

**Find** · [open line 242](../../../backend/models.py#L242)

```python
class Rental(Base):
```

**Add above** (paste at the start of the found line)

```python
class NodeFavorite(Base):
    """One row = one user saved one node."""
    __tablename__ = "node_favorites"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow)


```

## backend/routers/nodes.py

### 2. Import the model

**Find** · [open line 18](../../../backend/routers/nodes.py#L18)

```python
from models import Node, NodeVerification, Rental, User, WorkspaceViolation
```

**Replace it with**

```python
from models import Node, NodeFavorite, NodeVerification, Rental, User, WorkspaceViolation
```

### 3. Add the three endpoints (they must be above /{node_id})

**Find** · [open line 118](../../../backend/routers/nodes.py#L118)

```python
@router.get("/worker-agent.zip", summary="Download the worker with setup instructions")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/favorites", summary="Ids of the nodes I saved")
def my_favorites(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [row.node_id for row in db.query(NodeFavorite).filter_by(user_id=user.id)]


@router.put("/{node_id}/favorite", summary="Save a node")
def add_favorite(node_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    node = db.get(Node, node_id)
    if node is None or node.status in HIDDEN:
        raise HTTPException(status_code=404, detail="Node not found.")
    if not db.get(NodeFavorite, (user.id, node_id)):
        db.add(NodeFavorite(user_id=user.id, node_id=node_id))
        db.commit()
    return {"node_id": node_id, "favorite": True}


@router.delete("/{node_id}/favorite", summary="Remove a saved node")
def remove_favorite(node_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(NodeFavorite).filter_by(user_id=user.id, node_id=node_id).delete()
    db.commit()
    return {"node_id": node_id, "favorite": False}


```

### 4. Clean up when a node is deleted

**Find** · [open line 236](../../../backend/routers/nodes.py#L236)

```python
        db.delete(node)
```

**Add above** (paste at the start of the found line)

```python
        db.query(NodeFavorite).filter_by(node_id=node_id).delete()
```

## frontend/src/features/marketplace/Marketplace.jsx

### 5. Import the API helper

**Find** · [open line 3](../../../frontend/src/features/marketplace/Marketplace.jsx#L3)

```jsx
import { useAuth } from '../../core/auth'
```

**Add above** (paste at the start of the found line)

```jsx
import { api } from '../../core/api'
```

### 6. Let the card know if it is saved

**Find** · [open line 23](../../../frontend/src/features/marketplace/Marketplace.jsx#L23)

```jsx
function GpuCard({ node, mine }) {
```

**Replace it with**

```jsx
function GpuCard({ node, mine, saved, onSave }) {
```

### 7. Draw the heart

**Find** · [open line 28](../../../frontend/src/features/marketplace/Marketplace.jsx#L28)

```jsx
        <span className="gpu-name">{node.gpu_model}</span>
```

**Replace it with**

```jsx
        <span className="gpu-name">{node.gpu_model}{' '}
          <button className="btn-link" onClick={onSave} aria-label={`${saved ? 'Unsave' : 'Save'} ${node.gpu_model}`}>{saved ? '♥' : '♡'}</button>
        </span>
```

### 8. Load my favourites and add the click function

**Find** · [open line 79](../../../frontend/src/features/marketplace/Marketplace.jsx#L79)

```jsx
  const available = ready?.length ?? 0
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const favorites = useSnapshot(['/nodes/favorites'])
  const savedIds = favorites.data?.[0] || []
  const [savedOnly, setSavedOnly] = useState(false)
  const toggleSaved = async (id) => {
    await api(`/nodes/${id}/favorite`, { method: savedIds.includes(id) ? 'DELETE' : 'PUT' })
    favorites.reload()
  }
```

### 9. Pass them to each card

**Find** · [open line 148](../../../frontend/src/features/marketplace/Marketplace.jsx#L148)

```jsx
              {nodes.map((n) => <GpuCard key={n.id} node={n} mine={n.host_id === user.id} />)}
```

**Replace it with**

```jsx
              {nodes.filter((n) => !savedOnly || savedIds.includes(n.id)).map((n) => <GpuCard key={n.id} node={n}
                mine={n.host_id === user.id} saved={savedIds.includes(n.id)} onSave={() => toggleSaved(n.id)} />)}
```

### 10. Add the switch

**Find** · [open line 124](../../../frontend/src/features/marketplace/Marketplace.jsx#L124)

```jsx
            <div className="section-title">Availability</div>
```

**Add below** (paste at the start of the line **after** it)

```jsx
            <div className="between" style={{ fontSize: 13, marginBottom: 12 }}>
              <span>Favourites only ({savedIds.length})</span>
              <Switch on={savedOnly} onChange={setSavedOnly} label="Favourites only" />
            </div>
```

## Check it

Restart the backend so the table is created. Click a heart, refresh the page, and it is still filled.

## Change it for another question

Undo in the database: `DROP TABLE node_favorites;`

## How to explain it

This is a many-to-many relation: many users can save many nodes. The two columns together are the primary key, so the same user cannot save the same node twice. `/favorites` must be above `/{node_id}`, because FastAPI checks routes from top to bottom and would read "favorites" as a node id.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: favourite; favorite; wishlist; bookmark; save node; like button; heart button; new table; many to many

<!-- made by _build/build.py, edits here are lost -->
