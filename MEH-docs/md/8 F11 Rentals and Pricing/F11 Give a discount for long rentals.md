# Give a discount for long rentals

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · API · Backend · Frontend

From 24 hours, the hourly rate is 10% lower. The lower rate is locked on the rental, so escrow, billing and refunds stay correct without other changes.

## backend/routers/rentals.py

### 1. Add the rule

**Find** · [open line 104](../../../backend/routers/rentals.py#L104)

```python
@router.post("", response_model=RentalOut, status_code=201, summary="Rent a GPU (reserve escrow)")
```

**Add above** (paste at the start of the found line)

```python
DISCOUNT_FROM_HOURS = 24
DISCOUNT = Decimal("0.10")


def discounted(rate, hours):
    return (rate * (1 - DISCOUNT)).quantize(Decimal("0.01")) if hours >= DISCOUNT_FROM_HOURS else rate


```

### 2. Import Decimal

**Find** · [open line 8](../../../backend/routers/rentals.py#L8)

```python
from datetime import datetime, timedelta
```

**Add below** (paste at the start of the line **after** it)

```python
from decimal import Decimal
```

### 3. Lock the lower rate

**Find** · [open line 118](../../../backend/routers/rentals.py#L118)

```python
    locked_rate = node.hourly_rate
```

**Replace it with**

```python
    locked_rate = discounted(node.hourly_rate, payload.hours)
```

## frontend/src/features/rentals/Booking.jsx

### 4. Calculate the same price in the page

**Find** · [open line 32](../../../frontend/src/features/rentals/Booking.jsx#L32)

```jsx
  const cost = Math.round(node.hourly_rate * 100) * Number(hours)
```

**Replace it with**

```jsx
  const discount = Number(hours) >= 24
  const rate = discount ? Math.round(node.hourly_rate * 90) / 100 : node.hourly_rate
  const cost = Math.round(rate * 100) * Number(hours)
```

### 5. Show it in the summary

**Find** · [open line 111](../../../frontend/src/features/rentals/Booking.jsx#L111)

```jsx
        <div className="between"><span className="muted">Rate (locked)</span><b className="num">{bdt(node.hourly_rate)}/hr</b></div>
```

**Replace it with**

```jsx
        <div className="between"><span className="muted">Rate (locked)</span><b className="num">{bdt(rate)}/hr</b></div>
        {discount ? <span className="badge ok">10% discount for 24 hours or more</span>
          : <small className="muted">Book 24 hours or more for a 10% discount.</small>}
```

## How to explain it

The server calculates the price again and never trusts a price from the browser. Someone can only ask for hours, not for a rate. The researcher who ends early keeps the lower rate. That could be a follow-up rule.

---

Search words: discount; 10 percent off; long rental cheaper; bulk price; weekly rate; offer; reduced price

<!-- made by _build/build.py, edits here are lost -->
