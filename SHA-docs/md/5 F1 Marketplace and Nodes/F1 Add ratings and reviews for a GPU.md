# Add ratings and reviews for a GPU

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Database · API · Backend · Frontend

Researchers who completed a rental can give 1 to 5 stars and a comment. The GPU page shows the average.

## backend/models.py

### 1. Create the table

**Find** · [open line 242](../../../backend/models.py#L242)

```python
class Rental(Base):
```

**Add above** (paste at the start of the found line)

```python
class NodeReview(Base):
    """One review per user per node."""
    __tablename__ = "node_reviews"
    __table_args__ = (UniqueConstraint("node_id", "user_id"),)

    id = Column(Integer, primary_key=True)
    node_id = Column(Integer, ForeignKey("nodes.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    stars = Column(Integer, nullable=False)
    comment = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


```

## backend/schemas.py

### 2. Describe and check the input

**Find** · [open line 113](../../../backend/schemas.py#L113)

```python
# ───────────────────────── F8 · Jobs ─────────────────────────
```

**Add above** (paste at the start of the found line)

```python
class ReviewIn(BaseModel):
    stars: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=500)


```

## backend/routers/nodes.py

### 3. Import the model and the schema

**Find** · [open line 18](../../../backend/routers/nodes.py#L18)

```python
from models import Node, NodeVerification, Rental, User, WorkspaceViolation
from schemas import NodeCreate, NodeOwner, NodePublic, NodeUpdate
```

**Replace it with**

```python
from models import Node, NodeReview, NodeVerification, Rental, User, WorkspaceViolation
from schemas import NodeCreate, NodeOwner, NodePublic, NodeUpdate, ReviewIn
```

### 4. Add the endpoints

**Find** · [open line 162](../../../backend/routers/nodes.py#L162)

```python
@router.get("/{node_id}", response_model=NodePublic, summary="Node detail")
```

**Add above** (paste at the start of the found line)

```python
def _has_rented(db, user, node_id):
    return db.query(Rental.id).filter_by(node_id=node_id, renter_id=user.id, status="completed").first() is not None


@router.get("/{node_id}/reviews", summary="Reviews and average rating")
def list_reviews(node_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (db.query(NodeReview, User.full_name).join(User, User.id == NodeReview.user_id)
            .filter(NodeReview.node_id == node_id).order_by(NodeReview.created_at.desc()).all())
    return {
        "average": round(sum(r.stars for r, _ in rows) / len(rows), 1) if rows else None,
        "count": len(rows), "can_review": _has_rented(db, user, node_id),
        "items": [{"id": r.id, "stars": r.stars, "comment": r.comment, "name": name, "created_at": r.created_at}
                  for r, name in rows],
    }


@router.post("/{node_id}/reviews", status_code=201, summary="Add or change my review")
def save_review(node_id: int, payload: ReviewIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not _has_rented(db, user, node_id):
        raise HTTPException(status_code=403, detail="Only researchers who completed a rental can review this node.")
    review = db.query(NodeReview).filter_by(node_id=node_id, user_id=user.id).first()
    if review is None:
        review = NodeReview(node_id=node_id, user_id=user.id)
        db.add(review)
    review.stars, review.comment = payload.stars, payload.comment
    db.commit()
    return list_reviews(node_id, db, user)


```

## frontend/src/features/marketplace/Reviews.jsx

### 5. Create this new file

**New file** `frontend/src/features/marketplace/Reviews.jsx`

```jsx
import { useState } from 'react'
import { api } from '../../core/api'
import { timeAgo } from '../../core/format'
import { Alert } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

const starText = (n) => '★'.repeat(n) + '☆'.repeat(5 - n)

export default function Reviews({ nodeId }) {
  const { data, error, setData } = useFetch(`/nodes/${nodeId}/reviews`)
  const [stars, setStars] = useState(5)
  const [comment, setComment] = useState('')
  const [problem, setProblem] = useState(null)

  const submit = async (e) => {
    e.preventDefault()
    setProblem(null)
    try {
      setData(await api(`/nodes/${nodeId}/reviews`, { method: 'POST', body: { stars, comment: comment.trim() || null } }))
      setComment('')
    } catch (err) {
      setProblem(err.message)
    }
  }

  return (
    <div className="card">
      <div className="section-title">Reviews {data?.count > 0 && `· ${data.average} / 5 (${data.count})`}</div>
      <Alert>{error || problem}</Alert>
      {data?.count === 0 && <p className="muted">No reviews yet.</p>}
      {data?.items.map((r) => (
        <div key={r.id} style={{ marginBottom: 12 }}>
          <div className="between"><b>{starText(r.stars)} {r.name}</b><small className="muted">{timeAgo(r.created_at)}</small></div>
          {r.comment && <div>{r.comment}</div>}
        </div>
      ))}
      {data?.can_review && (
        <form onSubmit={submit} className="stack" style={{ gap: 10 }}>
          <select className="select" value={stars} onChange={(e) => setStars(Number(e.target.value))} aria-label="Stars">
            {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{starText(n)}</option>)}
          </select>
          <textarea className="input" maxLength={500} placeholder="How was this GPU?" value={comment} onChange={(e) => setComment(e.target.value)} />
          <button className="btn btn-primary">Save review</button>
        </form>
      )}
    </div>
  )
}
```

## frontend/src/features/marketplace/NodeDetail.jsx

### 6. Import it

**Find** · [open line 6](../../../frontend/src/features/marketplace/NodeDetail.jsx#L6)

```jsx
import { Reputation } from './Marketplace'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import Reviews from './Reviews'
```

### 7. Show it on the GPU page

**Find** · [open line 93](../../../frontend/src/features/marketplace/NodeDetail.jsx#L93)

```jsx
          <div className="card stack">
            <div className="section-title">Node reputation</div>
```

**Add above** (paste at the start of the found line)

```jsx
          <Reviews nodeId={node.id} />
```

## Check it

Restart the backend. In the practice data, Shahriar completed a rental on the RTX 3090, so the form appears there and not on other GPUs.

## How to explain it

The rule "only people who rented it can review it" is checked in the backend. Hiding the form in React is only for comfort, because anyone can call the API directly. The unique constraint allows one review per user and node.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: rating; review; stars; feedback; comment on node; average rating; only renters can review

<!-- made by _build/build.py, edits here are lost -->
