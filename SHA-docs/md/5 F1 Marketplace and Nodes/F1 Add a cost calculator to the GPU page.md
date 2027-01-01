# Add a cost calculator to the GPU page

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Frontend

The user types hours and sees the total price immediately, with 10% off from 24 hours (a display example only, billing does not change).

## frontend/src/features/marketplace/NodeDetail.jsx

### 1. Import useState

**Find** · [open line 1](../../../frontend/src/features/marketplace/NodeDetail.jsx#L1)

```jsx
import { Link, useParams } from 'react-router-dom'
```

**Add above** (paste at the start of the found line)

```jsx
import { useState } from 'react'
```

### 2. Add a small component

**Find** · [open line 10](../../../frontend/src/features/marketplace/NodeDetail.jsx#L10)

```jsx
export default function NodeDetail() {
```

**Add above** (paste at the start of the found line)

```jsx
function CostCalculator({ rate }) {
  const [hours, setHours] = useState('1')
  const n = Number(hours)
  const valid = Number.isInteger(n) && n > 0
  const total = n * rate * (n >= 24 ? 0.9 : 1)
  return (
    <div>
      <label htmlFor="calc-hours" className="muted">Estimate the cost for how many hours?</label>
      <input id="calc-hours" className="input" type="number" min="1" value={hours} onChange={(e) => setHours(e.target.value)} />
      <p className="help">{valid ? <>Total: <b>{bdt(total)}</b>{n >= 24 && ' (10% long-rental discount)'}</> : 'Enter a whole number of hours.'}</p>
    </div>
  )
}

```

### 3. Show it under the price

**Find** · [open line 83](../../../frontend/src/features/marketplace/NodeDetail.jsx#L83)

```jsx
            <div className="price" style={{ fontSize: 30 }}>{bdt(node.hourly_rate)}<span className="u">/hr</span></div>
```

**Add below** (paste at the start of the line **after** it)

```jsx
            <CostCalculator rate={node.hourly_rate} />
```

## Check it

Open a GPU and type `10`. The total is 10 × the hourly rate.

## How to explain it

`useState` stores the typed hours. The total is not stored: it is calculated on every render, so it can never be out of date.

---

Search words: calculate cost; cost calculator; total price for hours; live calculation; estimate price; discount

<!-- made by _build/build.py, edits here are lost -->
