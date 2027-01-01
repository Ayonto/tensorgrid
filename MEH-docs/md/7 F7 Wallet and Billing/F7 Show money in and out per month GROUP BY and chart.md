# Show money in and out per month (GROUP BY and chart)

[Index](../00%20INDEX.md) · F7 Wallet and Billing · API · Backend · Frontend

A new endpoint adds up charges and earnings for each month. The wallet shows a small bar for each of the last 6 months.

## backend/routers/wallet.py

### 1. Add the endpoint

**Find** · [open line 135](../../../backend/routers/wallet.py#L135)

```python
@router.get("/transactions", response_model=list[TransactionOut], summary="Transaction history (ledger)")
```

**Add above** (paste at the start of the found line)

```python
@router.get("/monthly", summary="Spent and earned in each of the last 6 months")
def monthly(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    wallet = get_or_create_wallet(db, user.id)
    db.commit()
    year, month = func.extract("year", Transaction.created_at), func.extract("month", Transaction.created_at)
    rows = (db.query(year, month, Transaction.type, func.sum(Transaction.amount))
            .filter(Transaction.wallet_id == wallet.id, Transaction.type.in_(("charge", "earning", "reversal")))
            .group_by(year, month, Transaction.type).all())
    months = {}
    for y, m, kind, total in rows:
        entry = months.setdefault(f"{int(y)}-{int(m):02}", {"spent": 0.0, "earned": 0.0})
        entry["spent" if kind == "charge" else "earned"] += -float(total) if kind == "charge" else float(total)
    return [{"month": name, **months[name]} for name in sorted(months)[-6:]]


```

## frontend/src/features/wallet/index.jsx

### 2. Load the numbers

**Find** · [open line 71](../../../frontend/src/features/wallet/index.jsx#L71)

```jsx
  const { data, error, reload } = useSnapshot(['/wallet', '/wallet/transactions', '/wallet/payments'])
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const { data: report } = useSnapshot(['/wallet/monthly'], 0)
  const months = report?.[0] || []
  const highest = Math.max(1, ...months.map(m => Math.max(m.spent, m.earned)))
```

### 3. Draw the bars

**Find** · [open line 124](../../../frontend/src/features/wallet/index.jsx#L124)

```jsx
    <section className="panel wallet-panel">
      <div className="panel-head"><h3>Recent activity</h3>
```

**Replace it with**

```jsx
    {months.length > 0 && <section className="panel wallet-panel">
      <div className="panel-head"><h3>Per month</h3></div>
      <div className="panel-body stack">{months.map(m => <div key={m.month}>
        <div className="between"><b>{m.month}</b><span className="num">Spent {bdt(m.spent)} · Earned {bdt(m.earned)}</span></div>
        <div className="meter"><span style={{ width: 100 * m.spent / highest + '%' }} /></div>
        <div className="meter ok" style={{ marginTop: 3 }}><span style={{ width: 100 * m.earned / highest + '%' }} /></div>
      </div>)}</div>
    </section>}
    <section className="panel wallet-panel">
      <div className="panel-head"><h3>Recent activity</h3>
```

## How to explain it

`EXTRACT(year …)` works in MySQL and TiDB, and SQLAlchemy translates it for SQLite. The refund of unused escrow is not income, so it is not counted.

---

Search words: monthly report; spending per month; chart of expenses; income vs spending; group by month; statistics; total spent

<!-- made by _build/build.py, edits here are lost -->
