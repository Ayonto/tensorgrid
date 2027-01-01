# Set a monthly spending limit (new table)

[Index](../00%20INDEX.md) · F7 Wallet and Billing · Database · API · Backend · Frontend

A researcher can set a limit for each month. A new rental is refused when its cost would go over the limit.

## backend/models.py

### 1. Add the table

**Find** · [open line 131](../../../backend/models.py#L131)

```python
class Node(Base):
```

**Add above** (paste at the start of the found line)

```python
class SpendingLimit(Base):
    """No row means no limit."""
    __tablename__ = "spending_limits"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True, autoincrement=False)
    monthly = Column(Numeric(12, 2), nullable=False)


```

## backend/schemas.py

### 2. Describe the request

**Find** · [open line 204](../../../backend/schemas.py#L204)

```python
class TransactionOut(BaseModel):
```

**Add above** (paste at the start of the found line)

```python
class SpendingLimitIn(BaseModel):
    monthly: Decimal | None = Field(default=None, gt=0, le=1_000_000, decimal_places=2)


```

### 3. Send the limit with the wallet

**Find** · [open line 189](../../../backend/schemas.py#L189)

```python
    sandbox_configured: bool
```

**Add below** (paste at the start of the line **after** it)

```python
    monthly_limit: float | None = None
```

## backend/routers/wallet.py

### 4. Import the table and the schema

**Find** · [open line 15](../../../backend/routers/wallet.py#L15)

```python
from models import Node, Rental, SandboxPayment, Transaction, User, Wallet
```

**Replace it with**

```python
from models import Node, Rental, SandboxPayment, SpendingLimit, Transaction, User, Wallet
from schemas import SpendingLimitIn
```

### 5. Send the limit

**Find** · [open line 41](../../../backend/routers/wallet.py#L41)

```python
    earned, available = _earnings(db, wallet)
    return {
```

**Replace it with**

```python
    earned, available = _earnings(db, wallet)
    limit = db.get(SpendingLimit, wallet.user_id)
    return {
        "monthly_limit": float(limit.monthly) if limit else None,
```

### 6. Add the endpoint

**Find** · [open line 135](../../../backend/routers/wallet.py#L135)

```python
@router.get("/transactions", response_model=list[TransactionOut], summary="Transaction history (ledger)")
```

**Add above** (paste at the start of the found line)

```python
@router.put("/limit", response_model=WalletOut, summary="Set or remove my monthly spending limit")
def set_limit(payload: SpendingLimitIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.get(SpendingLimit, user.id)
    if payload.monthly is None:
        if row:
            db.delete(row)
    elif row:
        row.monthly = payload.monthly
    else:
        db.add(SpendingLimit(user_id=user.id, monthly=payload.monthly))
    db.commit()
    return _wallet_out(db, get_or_create_wallet(db, user.id))


```

## backend/routers/rentals.py

### 7. Import the table

**Find** · [open line 16](../../../backend/routers/rentals.py#L16)

```python
from models import Node, NodeBookingPolicy, Rental, RentalNotice, RentalQueue, User
```

**Replace it with**

```python
from models import Node, NodeBookingPolicy, Rental, RentalNotice, RentalQueue, SpendingLimit, User
```

### 8. Check the limit before the money is held

**Find** · [open line 120](../../../backend/routers/rentals.py#L120)

```python
    if max_cost > MAX_MONEY:
        raise HTTPException(422, "Rental cost exceeds the supported wallet limit.")
```

**Add below** (paste at the start of the line **after** it)

```python
    limit = db.get(SpendingLimit, user.id)
    if limit:
        from routers.wallet import _wallet_out
        planned = _wallet_out(db, wallet)["spent_this_month"] + float(wallet.reserved) + float(max_cost)
        if planned > float(limit.monthly):
            raise HTTPException(409, f"This rental would pass your monthly limit of ৳{limit.monthly:.2f}.")
```

## frontend/src/features/wallet/index.jsx

### 9. Create the form

**Find** · [open line 68](../../../frontend/src/features/wallet/index.jsx#L68)

```jsx
function Wallet({ host = false }) {
```

**Add above** (paste at the start of the found line)

```jsx
function LimitForm({ value, onSaved }) {
  const [limit, setLimit] = useState(value == null ? '' : String(value))
  const [error, setError] = useState('')
  const save = async e => {
    e.preventDefault()
    try {
      await api('/wallet/limit', { method: 'PUT', body: { monthly: limit || null } })
      setError('')
      onSaved(limit ? 'Monthly limit is now ' + bdt(limit) + '.' : 'Monthly limit removed.')
    } catch (err) { setError(err.message) }
  }
  return <form onSubmit={save} className="stack" style={{ gap: 8 }}>
    <label htmlFor="monthly-limit">Monthly spending limit (BDT)</label>
    <div className="row gap-sm">
      <input className="input" id="monthly-limit" type="number" min="1" step="0.01" placeholder="No limit" value={limit} onChange={e => setLimit(e.target.value)} />
      <button className="btn btn-outline">Save limit</button>
    </div>
    <Alert>{error}</Alert>
  </form>
}

```

### 10. Show it under the quick actions

**Find** · [open line 108](../../../frontend/src/features/wallet/index.jsx#L108)

```jsx
        <div className="empty-note">{holds.length
```

**Add above** (paste at the start of the found line)

```jsx
        <LimitForm value={summary.monthly_limit} onSaved={msg => { setNotice(msg); reload() }} />
```

## Change it for another question

Extending a rental does not check the limit yet. Copy the same `if limit:` block into `extend_rental`, with `extra` in place of `max_cost`.

## How to explain it

The check counts money that is already spent and money that is held in escrow. Otherwise three rentals at the same time could pass the limit together.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: budget; spending limit; monthly limit; cap; stop spending; parental control; maximum per month

<!-- made by _build/build.py, edits here are lost -->
