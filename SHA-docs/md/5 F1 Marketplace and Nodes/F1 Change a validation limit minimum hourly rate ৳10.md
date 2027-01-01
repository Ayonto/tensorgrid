# Change a validation limit (minimum hourly rate ৳10)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend · Frontend

Changes the lowest allowed rate from ৳0.01 to ৳10 in all three places.

## backend/schemas.py

### 1. New nodes

**Find** · [open line 53](../../../backend/schemas.py#L53)

```python
    hourly_rate: Decimal = Field(gt=0, le=100000, decimal_places=2, description="BDT per hour")
```

**Replace it with**

```python
    hourly_rate: Decimal = Field(ge=10, le=100000, decimal_places=2, description="BDT per hour")
```

### 2. Edited nodes

**Find** · [open line 71](../../../backend/schemas.py#L71)

```python
    hourly_rate: Decimal | None = Field(default=None, gt=0, le=100000, decimal_places=2)
    temperature_limit_c: int | None = Field(default=None, ge=50, le=100)
```

**Replace it with**

```python
    hourly_rate: Decimal | None = Field(default=None, ge=10, le=100000, decimal_places=2)
    temperature_limit_c: int | None = Field(default=None, ge=50, le=100)
```

## frontend/src/features/marketplace/NodeForm.jsx

### 3. The message in the form

**Find** · [open line 30](../../../frontend/src/features/marketplace/NodeForm.jsx#L30)

```jsx
  if (!/^\d+(\.\d{1,2})?$/.test(v.hourly_rate) || rate <= 0 || rate > 100000) {
    e.hourly_rate = 'Enter ৳0.01 to ৳100,000 with up to two decimal places.'
```

**Replace it with**

```jsx
  if (!/^\d+(\.\d{1,2})?$/.test(v.hourly_rate) || rate < 10 || rate > 100000) {
    e.hourly_rate = 'Enter ৳10 to ৳100,000 with up to two decimal places.'
```

## Check it

Try to save a rate of 5. One old test sends a rate of 1, so it needs a new number after this change.

## Change it for another question

Pydantic words: `ge` ≥ · `gt` > · `le` ≤ · `lt` < · `min_length` · `max_length` · `pattern` (regex). A field without a default is required.

The Pricing page (Member 2) uses `PricingUpdate` in schemas.py. Change that too if the rule must apply everywhere.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f1_nodes.py::test_only_owner_can_edit_or_remove`.

---

Search words: change validation; minimum price; maximum price; change limit; min value; max value; required; text length

<!-- made by _build/build.py, edits here are lost -->
