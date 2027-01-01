# Save every estimate and show the history

[Index](../00%20INDEX.md) · F4 AI Estimation · Database · API · Backend · Frontend

Each successful estimate is stored. The popup shows your last 5.

## backend/models.py

### 1. Create the table

**Find** · [open line 242](../../../backend/models.py#L242)

```python
class Rental(Base):
```

**Add above** (paste at the start of the found line)

```python
class EstimateRecord(Base):
    """One saved answer of the resource estimator."""
    __tablename__ = "estimate_records"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    model_name = Column(String(120), nullable=False)
    batch_size = Column(Integer, nullable=False)
    vram_gb = Column(Float, nullable=False)
    system_ram_gb = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


```

## backend/routers/estimate.py

### 2. Import the database tools

**Find** · [open line 17](../../../backend/routers/estimate.py#L17)

```python
import config
from deps import get_current_user
from models import User
```

**Replace it with**

```python
from sqlalchemy.orm import Session

import config
from database import get_db
from deps import get_current_user
from models import EstimateRecord, User
```

### 3. Add the history endpoint and open the database in the estimate function

**Find** · [open line 138](../../../backend/routers/estimate.py#L138)

```python
@router.post("", response_model=EstimateOut, summary="Estimate VRAM and system RAM for a planned run (advisory)")
def estimate(payload: EstimateRequest, _: User = Depends(get_current_user)):
```

**Replace it with**

```python
@router.get("/history", summary="My last 5 estimates")
def history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (db.query(EstimateRecord).filter_by(user_id=user.id)
            .order_by(EstimateRecord.created_at.desc(), EstimateRecord.id.desc()).limit(5).all())
    return [{"id": r.id, "model_name": r.model_name, "batch_size": r.batch_size, "vram_gb": r.vram_gb,
             "system_ram_gb": r.system_ram_gb, "created_at": r.created_at} for r in rows]


@router.post("", response_model=EstimateOut, summary="Estimate VRAM and system RAM for a planned run (advisory)")
def estimate(payload: EstimateRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
```

### 4. Save the answer

**Find** · [open line 144](../../../backend/routers/estimate.py#L144)

```python
    return {**result, "advisory": True, "model": config.GEMINI_MODEL,
```

**Add above** (paste at the start of the found line)

```python
    db.add(EstimateRecord(user_id=user.id, model_name=payload.model_name, batch_size=payload.batch_size,
                          vram_gb=result["vram_gb"], system_ram_gb=result["system_ram_gb"]))
    db.commit()
```

## frontend/src/features/marketplace/EstimateResources.jsx

### 5. Import the loading hook and the date helper

**Find** · [open line 4](../../../frontend/src/features/marketplace/EstimateResources.jsx#L4)

```jsx
import { Alert, Switch } from '../../core/ui'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import { useFetch } from '../../core/useFetch'
import { timeAgo } from '../../core/format'
```

### 6. Load the history

**Find** · [open line 106](../../../frontend/src/features/marketplace/EstimateResources.jsx#L106)

```jsx
  const [result, setResult] = useState(null)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const past = useFetch('/estimate/history')
```

### 7. Reload it after a new estimate

**Find** · [open line 125](../../../frontend/src/features/marketplace/EstimateResources.jsx#L125)

```jsx
      setResult(await api('/estimate', { method: 'POST', body: payload(f) }))
```

**Add below** (paste at the start of the line **after** it)

```jsx
      past.reload()
```

### 8. Show the list above the buttons

**Find** · [open line 188](../../../frontend/src/features/marketplace/EstimateResources.jsx#L188)

```jsx
            <div className="actions" style={{ marginTop: 4 }}>
```

**Add above** (paste at the start of the found line)

```jsx
            {past.data?.length > 0 && (
              <div style={{ marginBottom: 12 }}>
                <div className="section-title">My recent estimates</div>
                {past.data.map((r) => (
                  <div className="between" key={r.id} style={{ fontSize: 13 }}>
                    <span>{r.model_name} · batch {r.batch_size}</span>
                    <span className="muted">{gb(r.vram_gb)} VRAM · {timeAgo(r.created_at)}</span>
                  </div>
                ))}
              </div>
            )}
```

## Check it

Restart the backend, run an estimate, press "Change inputs", and see the list.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: estimate history; save result; recent estimates; store AI answer; log; previous searches

<!-- made by _build/build.py, edits here are lost -->
