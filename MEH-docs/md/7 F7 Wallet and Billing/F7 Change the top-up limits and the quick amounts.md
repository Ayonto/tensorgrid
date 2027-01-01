# Change the top-up limits and the quick amounts

[Index](../00%20INDEX.md) · F7 Wallet and Billing · API · Frontend

The smallest top-up becomes ৳50 and the largest ৳100,000. The server checks it (`schemas.py`), and the page checks it too for a quick message.

## backend/schemas.py

### 1. Change the rule on the server

**Find** · [open line 193](../../../backend/schemas.py#L193)

```python
    amount: Decimal = Field(ge=10, le=500000, decimal_places=2, description="Sandbox BDT")
```

**Replace it with**

```python
    amount: Decimal = Field(ge=50, le=100000, decimal_places=2, description="Sandbox BDT")
```

## frontend/src/features/wallet/AddFunds.jsx

### 2. Change the check in the page

**Find** · [open line 13](../../../frontend/src/features/wallet/AddFunds.jsx#L13)

```jsx
Number(amount) >= 10 && Number(amount) <= 500000
```

**Replace it with**

```jsx
Number(amount) >= 50 && Number(amount) <= 100000
```

### 3. Change the input limits

**Find** · [open line 39](../../../frontend/src/features/wallet/AddFunds.jsx#L39)

```jsx
min="10" max="500000" step="0.01"
```

**Replace it with**

```jsx
min="50" max="100000" step="0.01"
```

### 4. Change the message

**Find** · [open line 42](../../../frontend/src/features/wallet/AddFunds.jsx#L42)

```jsx
Enter ৳10 to ৳500,000 with up to two decimal places.
```

**Replace it with**

```jsx
Enter ৳50 to ৳100,000 with up to two decimal places.
```

### 5. Change the quick buttons

**Find** · [open line 45](../../../frontend/src/features/wallet/AddFunds.jsx#L45)

```jsx
[500, 1000, 2000, 5000].map
```

**Replace it with**

```jsx
[500, 1000, 2000, 5000, 10000].map
```

## How to explain it

The browser check is only for comfort. Anyone can send a request without the page, so the rule in `schemas.py` is the real one.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f7_payments.py`.

---

Search words: minimum top up; maximum deposit; change limit add funds; quick amount buttons; 10000 button; validation

<!-- made by _build/build.py, edits here are lost -->
