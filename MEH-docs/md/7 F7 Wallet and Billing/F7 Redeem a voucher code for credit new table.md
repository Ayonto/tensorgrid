# Redeem a voucher code for credit (new table)

[Index](../00%20INDEX.md) · F7 Wallet and Billing · Database · API · Backend · Frontend

Codes are written in the program. A new table remembers who used which code, so each person can use a code once.

## backend/models.py

### 1. Add the table

**Find** · [open line 131](../../../backend/models.py#L131)

```python
class Node(Base):
```

**Add above** (paste at the start of the found line)

```python
class VoucherUse(Base):
    """One row for each person and code. The double key makes a second use impossible."""
    __tablename__ = "voucher_uses"

    code = Column(String(30), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    used_at = Column(DateTime, default=datetime.utcnow, nullable=False)


```

## backend/routers/wallet.py

### 2. Import the table and the error

**Find** · [open line 15](../../../backend/routers/wallet.py#L15)

```python
from models import Node, Rental, SandboxPayment, Transaction, User, Wallet
```

**Replace it with**

```python
from sqlalchemy.exc import IntegrityError
from models import Node, Rental, SandboxPayment, Transaction, User, VoucherUse, Wallet
```

### 3. Add the codes and the endpoint

**Find** · [open line 135](../../../backend/routers/wallet.py#L135)

```python
@router.get("/transactions", response_model=list[TransactionOut], summary="Transaction history (ledger)")
```

**Add above** (paste at the start of the found line)

```python
VOUCHERS = {"WELCOME100": 100, "CSE471": 471}


@router.post("/voucher/{code}", summary="Add the credit of a voucher code, once per user")
def use_voucher(code: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    code = code.strip().upper()
    if code not in VOUCHERS:
        raise HTTPException(404, "This voucher code does not exist.")
    wallet = get_or_create_wallet(db, user.id, lock=True)
    db.add(VoucherUse(code=code, user_id=user.id))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "You have already used this code.")
    wallet.balance += VOUCHERS[code]
    record_txn(db, wallet, type="topup", amount=VOUCHERS[code], reference=f"Voucher {code}")
    db.commit()
    return {"added": VOUCHERS[code], "balance": float(wallet.balance)}


```

## frontend/src/features/wallet/AddFunds.jsx

### 4. Create the small form

**Find** · [open line 8](../../../frontend/src/features/wallet/AddFunds.jsx#L8)

```jsx
export default function AddFunds() {
```

**Add above** (paste at the start of the found line)

```jsx
function Voucher({ onDone }) {
  const [code, setCode] = useState('')
  const [message, setMessage] = useState(null)
  const redeem = async () => {
    try {
      const result = await api('/wallet/voucher/' + encodeURIComponent(code.trim()), { method: 'POST' })
      setMessage({ kind: 'ok', text: bdt(result.added) + ' added. New balance: ' + bdt(result.balance) + '.' })
      setCode('')
      onDone()
    } catch (e) { setMessage({ kind: 'err', text: e.message }) }
  }
  return <section className="card stack" style={{ marginBottom: 18 }}>
    <h2 className="section-title" style={{ margin: 0 }}>Voucher</h2>
    <div className="row gap-sm">
      <input className="input" aria-label="Voucher code" placeholder="WELCOME100" value={code} onChange={e => setCode(e.target.value)} />
      <button type="button" className="btn btn-outline" disabled={!code.trim()} onClick={redeem}>Redeem</button>
    </div>
    <Alert kind={message?.kind} onClose={() => setMessage(null)}>{message?.text}</Alert>
  </section>
}

```

### 5. Show it above the payment form

**Find** · [open line 32](../../../frontend/src/features/wallet/AddFunds.jsx#L32)

```jsx
    {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
```

**Add below** (paste at the start of the line **after** it)

```jsx
    <Voucher onDone={reload} />
```

## How to explain it

The rule "once per user" is in the database as a primary key of two columns. Even two requests at the same moment cannot both succeed.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: promo code; coupon; voucher; gift code; bonus credit; redeem; referral; one time code

<!-- made by _build/build.py, edits here are lost -->
