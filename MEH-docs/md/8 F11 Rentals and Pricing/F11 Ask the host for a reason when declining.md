# Ask the host for a reason when declining

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Database · API · Backend · Frontend

The host can write why a request is declined. The researcher sees the reason in My rentals. A small new table keeps it.

## backend/models.py

### 1. Add the table

**Find** · [open line 262](../../../backend/models.py#L262)

```python
class RentalNotice(Base):
```

**Add above** (paste at the start of the found line)

```python
class RentalDecline(Base):
    """Why the host refused a request."""
    __tablename__ = "rental_declines"

    rental_id = Column(Integer, ForeignKey("rentals.id"), primary_key=True, autoincrement=False)
    reason = Column(String(200), nullable=False)


```

## backend/schemas.py

### 2. Describe the request

**Find** · [open line 240](../../../backend/schemas.py#L240)

```python
class PricingUpdate(BaseModel):
```

**Add above** (paste at the start of the found line)

```python
class DeclineRental(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    reason: str = Field(default="", max_length=200)


```

### 3. Send the reason in the answer

**Find** · [open line 261](../../../backend/schemas.py#L261)

```python
class RentalOut(BaseModel):
```

**Add below** (paste at the start of the line **after** it)

```python
    decline_reason: str | None = None
```

## backend/routers/rentals.py

### 4. Import both

**Find** · [open line 21](../../../backend/routers/rentals.py#L21)

```python
from schemas import CompleteRental, ExtendRental, PricingUpdate, RefundCharge, RentalCreate, RentalNoticeOut, RentalOut
```

**Replace it with**

```python
from models import RentalDecline
from schemas import (CompleteRental, DeclineRental, ExtendRental, PricingUpdate, RefundCharge, RentalCreate,
                     RentalNoticeOut, RentalOut)
```

### 5. Read the reason

**Find** · [open line 27](../../../backend/routers/rentals.py#L27)

```python
    node = db.get(Node, rental.node_id)
    estimate = None
```

**Replace it with**

```python
    node = db.get(Node, rental.node_id)
    refused = db.get(RentalDecline, rental.id) if rental.status == "cancelled" else None
    estimate = None
```

### 6. Put it in the answer

**Find** · [open line 34](../../../backend/routers/rentals.py#L34)

```python
        "id": rental.id,
        "node_id": rental.node_id,
```

**Replace it with**

```python
        "id": rental.id,
        "decline_reason": refused.reason if refused else None,
        "node_id": rental.node_id,
```

### 7. Save it when the host declines

**Find** · [open line 254](../../../backend/routers/rentals.py#L254)

```python
def decline_rental(rental_id: int, db: Session = Depends(get_db), host: User = Depends(require_host)):
    rental, node = _host_request(db, rental_id, host)
```

**Replace it with**

```python
def decline_rental(rental_id: int, payload: DeclineRental | None = None, db: Session = Depends(get_db),
                   host: User = Depends(require_host)):
    rental, node = _host_request(db, rental_id, host)
    if payload and payload.reason:
        db.add(RentalDecline(rental_id=rental.id, reason=payload.reason))
```

## frontend/src/features/rentals/HostRentals.jsx

### 8. Remember the text

**Find** · [open line 52](../../../frontend/src/features/rentals/HostRentals.jsx#L52)

```jsx
  const [action, setAction] = useState(null)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [reason, setReason] = useState('')
```

### 9. Send it

**Find** · [open line 60](../../../frontend/src/features/rentals/HostRentals.jsx#L60)

```jsx
      const result = await api('/rentals/' + action.rental.id + '/' + action.kind, { method: 'POST' })
```

**Replace it with**

```jsx
      const result = await api('/rentals/' + action.rental.id + '/' + action.kind, {
        method: 'POST', body: action.kind === 'decline' ? { reason } : undefined,
      })
      setReason('')
```

### 10. Draw the box in the popup

**Find** · [open line 112](../../../frontend/src/features/rentals/HostRentals.jsx#L112)

```jsx
      <p>{accept ? 'The rental starts immediately.' : bdt(action.rental.max_cost) + ' will return to the researcher’s wallet.'}</p>
```

**Add below** (paste at the start of the line **after** it)

```jsx
      {!accept && <div className="field"><label htmlFor="reason">Reason (the researcher can read it)</label>
        <input className="input" id="reason" maxLength="200" value={reason} onChange={e => setReason(e.target.value)} /></div>}
```

## frontend/src/features/rentals/index.jsx

### 11. Show it to the researcher

**Find** · [open line 67](../../../frontend/src/features/rentals/index.jsx#L67)

```jsx
            <td data-label="Status"><div><StatusBadge status={r.status} />{hold && <Remaining hold={hold} />}</div></td>
```

**Replace it with**

```jsx
            <td data-label="Status"><div><StatusBadge status={r.status} />{hold && <Remaining hold={hold} />}
              {r.decline_reason && <small className="muted">Host: {r.decline_reason}</small>}</div></td>
```

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: reject reason; why declined; decline message; reason for rejection; feedback to researcher

<!-- made by _build/build.py, edits here are lost -->
