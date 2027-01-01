# Filter transactions by date

[Index](../00%20INDEX.md) · F7 Wallet and Billing · API · Backend · Frontend

Two date boxes on the Transactions page. The API gets `date_from` and `date_to`, so Postman can use them too.

## backend/routers/wallet.py

### 1. Import date

**Find** · [open line 2](../../../backend/routers/wallet.py#L2)

```python
from datetime import datetime
```

**Replace it with**

```python
from datetime import date, datetime, timedelta
```

### 2. Accept the dates

**Find** · [open line 140](../../../backend/routers/wallet.py#L140)

```python
                                    description="topup|escrow|charge|refund|earning|reversal|payout"),
```

**Add below** (paste at the start of the line **after** it)

```python
    date_from: date | None = None,
    date_to: date | None = None,
```

### 3. Use them in the query

**Find** · [open line 146](../../../backend/routers/wallet.py#L146)

```python
        query = query.filter(Transaction.type == type_filter)
```

**Add below** (paste at the start of the line **after** it)

```python
    if date_from:
        query = query.filter(Transaction.created_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        query = query.filter(Transaction.created_at < datetime.combine(date_to, datetime.min.time()) + timedelta(days=1))
```

## frontend/src/features/wallet/Activity.jsx

### 4. Send the dates

**Find** · [open line 74](../../../frontend/src/features/wallet/Activity.jsx#L74)

```jsx
  const { data, error, reload } = useSnapshot(['/wallet/transactions'])
```

**Replace it with**

```jsx
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const dates = new URLSearchParams()
  if (from) dates.set('date_from', from)
  if (to) dates.set('date_to', to)
  const { data, error, reload } = useSnapshot(['/wallet/transactions?' + dates])
```

### 5. Draw the date boxes

**Find** · [open line 109](../../../frontend/src/features/wallet/Activity.jsx#L109)

```jsx
    {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
    {data ? <div className="panel">
```

**Replace it with**

```jsx
    <div className="filterbar" style={{ marginBottom: 14 }}>
      <label className="muted">From <input className="input" style={{ width: 'auto' }} type="date" aria-label="From date" value={from} max={to} onChange={e => setFrom(e.target.value)} /></label>
      <label className="muted">To <input className="input" style={{ width: 'auto' }} type="date" aria-label="To date" value={to} min={from} onChange={e => setTo(e.target.value)} /></label>
    </div>
    {error && <Alert>{error} <button className="btn-link" onClick={reload}>Retry</button></Alert>}
    {data ? <div className="panel">
```

## How to explain it

`date_to` is inclusive: the query uses "smaller than the next day", because a transaction has a time and not only a date. Dates are in UTC.

---

Search words: date range; from to date; transactions this month; filter history; between two dates; statement period

<!-- made by _build/build.py, edits here are lost -->
