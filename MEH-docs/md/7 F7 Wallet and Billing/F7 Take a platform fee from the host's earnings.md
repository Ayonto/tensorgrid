# Take a platform fee from the host's earnings

[Index](../00%20INDEX.md) · F7 Wallet and Billing · Backend · Frontend

The researcher pays the same. The host gets the amount, and 5% goes away as a separate line in the history.

## backend/billing.py

### 1. Set the percentage

**Find** · [open line 14](../../../backend/billing.py#L14)

```python
MAX_MONEY = Decimal("9999999999.99")
```

**Add below** (paste at the start of the line **after** it)

```python
PLATFORM_FEE = Decimal("0.05")      # 5% of what the host earns
```

### 2. Take the fee when a rental is settled

**Find** · [open line 212](../../../backend/billing.py#L212)

```python
        record_txn(db, host, type="earning", amount=charge, rental_id=rental.id,
                   reference=f"Rental #{rental.id} · {node.gpu_model} · {minutes} min")
```

**Add below** (paste at the start of the line **after** it)

```python
        fee = (charge * PLATFORM_FEE).quantize(CENT)
        if fee:
            host.balance -= fee
            record_txn(db, host, type="fee", amount=-fee, rental_id=rental.id,
                       reference=f"Rental #{rental.id} · platform fee {PLATFORM_FEE:.0%}")
```

## backend/routers/wallet.py

### 3. Count the fee in the earnings

**Find** · [open line 25](../../../backend/routers/wallet.py#L25)

```python
        Transaction.type.in_(("earning", "reversal", "payout")),
```

**Replace it with**

```python
        Transaction.type.in_(("earning", "reversal", "payout", "fee")),
```

### 4. Subtract it

**Find** · [open line 27](../../../backend/routers/wallet.py#L27)

```python
    earned = totals.get("earning", 0) + totals.get("reversal", 0)
```

**Replace it with**

```python
    earned = totals.get("earning", 0) + totals.get("reversal", 0) + totals.get("fee", 0)
```

## frontend/src/features/wallet/Activity.jsx

### 5. Give the new type a name and colour

**Find** · [open line 10](../../../frontend/src/features/wallet/Activity.jsx#L10)

```jsx
  reversal: ['Reversal', 'err'],
```

**Add below** (paste at the start of the line **after** it)

```jsx
  fee: ['Platform fee', 'busy'],
```

## Change it for another question

VAT for the researcher is different: it must be part of the escrow. Add it to `max_cost` in `rent_gpu`, or the money may not be there at the end.

An admin refund takes back the full earning from the host, so the host loses the fee too. Say this if someone asks, or add the fee to `refund_charge`.

## How to explain it

`Decimal` and one rounding step keep the money exact. The fee is its own ledger row, so charge and earning still match each other.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f7_billing.py`.

---

Search words: platform fee; commission; 5 percent; service charge; tax; vat; deduct from host; percentage

<!-- made by _build/build.py, edits here are lost -->
