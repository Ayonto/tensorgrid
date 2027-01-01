# Warn when the balance is low

[Index](../00%20INDEX.md) · F7 Wallet and Billing · Frontend

A yellow message in the wallet when less than ৳500 is available.

## frontend/src/features/wallet/index.jsx

### 1. Set the limit

**Find** · [open line 68](../../../frontend/src/features/wallet/index.jsx#L68)

```jsx
function Wallet({ host = false }) {
```

**Add above** (paste at the start of the found line)

```jsx
const LOW_BALANCE = 500

```

### 2. Show the message

**Find** · [open line 88](../../../frontend/src/features/wallet/index.jsx#L88)

```jsx
    <Alert>{holdError}</Alert>
```

**Add below** (paste at the start of the line **after** it)

```jsx
    {!host && summary.balance < LOW_BALANCE && <Alert kind="warn">Your balance is below {bdt(LOW_BALANCE)}.{' '}
      <Link className="btn-link" to="/wallet/add-funds">Add funds</Link></Alert>}
```

## Change it for another question

Better rule: warn when the money is not enough for one more hour of the running rental: `holds.some((h) => h.rate > summary.balance)`.

---

Search words: low balance warning; alert; not enough money; notify balance below; threshold; reminder top up

<!-- made by _build/build.py, edits here are lost -->
