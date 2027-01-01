# Send credit to another user

[Index](../00%20INDEX.md) · F7 Wallet and Billing · API · Backend · Frontend

A form with an email and an amount. Both wallets are locked and changed in one transaction, so money cannot disappear or be created.

## backend/schemas.py

### 1. Describe the request

**Find** · [open line 204](../../../backend/schemas.py#L204)

```python
class TransactionOut(BaseModel):
```

**Add above** (paste at the start of the found line)

```python
class SendCredit(BillingAction):
    email: str = Field(min_length=3, max_length=255)
    amount: Decimal = Field(ge=1, le=50000, decimal_places=2)


```

## backend/routers/wallet.py

### 2. Import it

**Find** · [open line 17](../../../backend/routers/wallet.py#L17)

```python
from schemas import AddFunds, TransactionOut, WalletOut, Withdraw
```

**Replace it with**

```python
from schemas import AddFunds, SendCredit, TransactionOut, WalletOut, Withdraw
```

### 3. Add the endpoint

**Find** · [open line 135](../../../backend/routers/wallet.py#L135)

```python
@router.get("/transactions", response_model=list[TransactionOut], summary="Transaction history (ledger)")
```

**Add above** (paste at the start of the found line)

```python
@router.post("/send", response_model=WalletOut, summary="Send test credit to another user")
def send_credit(payload: SendCredit, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    begin_write(db)
    other = db.query(User).filter(User.email == payload.email.strip().lower(), User.status == "active").first()
    if other is None:
        raise HTTPException(404, "No active user has this email.")
    if other.id == user.id:
        raise HTTPException(422, "You cannot send credit to yourself.")
    claim_request(db, user.id, payload.request_id)
    # Always lock in the same order. Two people sending to each other cannot block forever.
    wallets = {uid: get_or_create_wallet(db, uid, lock=True) for uid in sorted((user.id, other.id))}
    mine, theirs = wallets[user.id], wallets[other.id]
    if mine.balance < payload.amount:
        raise HTTPException(402, f"Only ৳{mine.balance:.2f} is available.")
    mine.balance -= payload.amount
    theirs.balance += payload.amount
    record_txn(db, mine, type="sent", amount=-payload.amount, reference=f"Sent to {other.full_name}")
    record_txn(db, theirs, type="received", amount=payload.amount, reference=f"Received from {user.full_name}")
    db.commit()
    return _wallet_out(db, mine)


```

## frontend/src/features/wallet/Activity.jsx

### 4. Give the two new types a name and colour

**Find** · [open line 10](../../../frontend/src/features/wallet/Activity.jsx#L10)

```jsx
  reversal: ['Reversal', 'err'],
```

**Add below** (paste at the start of the line **after** it)

```jsx
  sent: ['Sent', 'busy'], received: ['Received', 'ok'],
```

## frontend/src/features/wallet/index.jsx

### 5. Create the popup

**Find** · [open line 68](../../../frontend/src/features/wallet/index.jsx#L68)

```jsx
function Wallet({ host = false }) {
```

**Add above** (paste at the start of the found line)

```jsx
function SendCredit({ onDone }) {
  const [email, setEmail] = useState('')
  const [amount, setAmount] = useState('')
  const [requestId] = useState(() => crypto.randomUUID())
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const submit = async () => {
    setBusy(true)
    try {
      await api('/wallet/send', { method: 'POST', body: { email, amount, request_id: requestId } })
      onDone(bdt(amount) + ' sent to ' + email + '.')
    } catch (e) { setBusy(false); setError(e.message) }
  }
  return <Confirm title="Send credit" confirmLabel="Send now" onCancel={() => !busy && onDone()} busy={busy}
    disabled={!email.includes('@') || !/^\d+(\.\d{1,2})?$/.test(amount) || Number(amount) < 1} onConfirm={submit}>
    <div className="field"><label htmlFor="send-email">Email of the other user</label>
      <input className="input" id="send-email" type="email" value={email} onChange={e => setEmail(e.target.value)} /></div>
    <div className="field"><label htmlFor="send-amount">Amount in BDT</label>
      <input className="input" id="send-amount" type="number" min="1" step="0.01" value={amount} onChange={e => setAmount(e.target.value)} /></div>
    <Alert>{error}</Alert>
  </Confirm>
}

```

### 6. Remember if the popup is open

**Find** · [open line 72](../../../frontend/src/features/wallet/index.jsx#L72)

```jsx
  const [withdraw, setWithdraw] = useState(false)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [sending, setSending] = useState(false)
```

### 7. Add the button

**Find** · [open line 103](../../../frontend/src/features/wallet/index.jsx#L103)

```jsx
        <Link className="btn btn-primary btn-block" to="/wallet/add-funds">Add funds</Link>
```

**Add below** (paste at the start of the line **after** it)

```jsx
        <button className="btn btn-outline btn-block" onClick={() => setSending(true)}>Send credit</button>
```

### 8. Show the popup

**Find** · [open line 129](../../../frontend/src/features/wallet/index.jsx#L129)

```jsx
    {withdraw && <Withdraw available={available} onDone={msg => {
```

**Add above** (paste at the start of the found line)

```jsx
    {sending && <SendCredit onDone={msg => { setSending(false); if (msg) { setNotice(msg); reload() } }} />}
```

## How to explain it

Three protections: the row lock stops two payments from using the same balance, one commit saves both sides or none, and the request id stops a double click.

---

Search words: transfer money; send balance; pay another user; wallet to wallet; share credit; gift

<!-- made by _build/build.py, edits here are lost -->
