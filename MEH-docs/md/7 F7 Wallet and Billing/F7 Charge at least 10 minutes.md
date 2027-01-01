# Charge at least 10 minutes

[Index](../00%20INDEX.md) · F7 Wallet and Billing · Backend

A very short rental is billed as 10 minutes. All billing uses one function, so there is only one place to change.

## backend/billing.py

### 1. Change the calculation

**Find** · [open line 154](../../../backend/billing.py#L154)

```python
        minutes = max(0, min(rental.hours * 60, int((through - rental.started_at).total_seconds() // 60)))
```

**Replace it with**

```python
        minutes = max(0, min(rental.hours * 60, int((through - rental.started_at).total_seconds() // 60)))
        if minutes:
            minutes = max(10, minutes)          # at least 10 minutes once the rental really ran
```

## Change it for another question

Round up started minutes: use `-(-seconds // 60)` with `seconds = int((through - rental.started_at).total_seconds())`.

The SRS says "only for actual billable time" (7.4). Mention that this rule changes that requirement.

## How to explain it

`compute_cost` is used for the live estimate and for the final bill, so both always show the same amount.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f7_billing.py::test_early_exit_only_full_confirmed_minutes_and_no_client_override`.

---

Search words: minimum charge; billing rule; charge per started minute; round up; minimum 10 minutes; change cost calculation

<!-- made by _build/build.py, edits here are lost -->
