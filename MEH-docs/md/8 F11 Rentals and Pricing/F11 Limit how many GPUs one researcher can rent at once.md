# Limit how many GPUs one researcher can rent at once

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Backend · API

A researcher can have at most 2 rentals that are active or requested.

## backend/routers/rentals.py

### 1. Write the number

**Find** · [open line 103](../../../backend/routers/rentals.py#L103)

```python
# ─────────────────── Researcher: rent & manage ───────────────────
```

**Add below** (paste at the start of the line **after** it)

```python
MAX_OPEN_RENTALS = 2


```

### 2. Check it

**Find** · [open line 116](../../../backend/routers/rentals.py#L116)

```python
    claim_request(db, user.id, payload.request_id)
    wallet = get_or_create_wallet(db, user.id, lock=True)
    locked_rate = node.hourly_rate
```

**Replace it with**

```python
    claim_request(db, user.id, payload.request_id)
    wallet = get_or_create_wallet(db, user.id, lock=True)
    if db.query(Rental).filter(Rental.renter_id == user.id, Rental.status.in_(("active", "requested"))).count() >= MAX_OPEN_RENTALS:
        raise HTTPException(409, f"You can have at most {MAX_OPEN_RENTALS} open rentals. End one first.")
    locked_rate = node.hourly_rate
```

## How to explain it

The check comes after the wallet row is locked. Two bookings sent at the same moment are handled one after the other, so both cannot pass the limit.

---

Search words: maximum active rentals; limit per user; one rental at a time; fair use; too many rentals; business rule

<!-- made by _build/build.py, edits here are lost -->
