# Set a minimum for withdrawals

[Index](../00%20INDEX.md) · F7 Wallet and Billing · API · Frontend

A host must withdraw at least ৳100.

## backend/schemas.py

### 1. Change the rule on the server

**Find** · [open line 201](../../../backend/schemas.py#L201)

```python
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
```

**Replace it with**

```python
    amount: Decimal = Field(ge=100, max_digits=12, decimal_places=2)
```

## frontend/src/features/wallet/index.jsx

### 2. Change the check in the page

**Find** · [open line 58](../../../frontend/src/features/wallet/index.jsx#L58)

```jsx
Number(amount) <= 0 || Number(amount) > available}
```

**Replace it with**

```jsx
Number(amount) < 100 || Number(amount) > available}
```

### 3. Tell the user

**Find** · [open line 60](../../../frontend/src/features/wallet/index.jsx#L60)

```jsx
    <p>This reduces your sandbox balance. No real money will be sent.</p>
```

**Replace it with**

```jsx
    <p>This reduces your sandbox balance. No real money will be sent. The minimum is {bdt(100)}.</p>
```

### 4. Change the input limit

**Find** · [open line 62](../../../frontend/src/features/wallet/index.jsx#L62)

```jsx
value={amount} min="0.01" step="0.01" max={available}
```

**Replace it with**

```jsx
value={amount} min="100" step="0.01" max={available}
```

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f7_billing.py::test_withdrawal_only_spends_unpaid_host_earnings`.

---

Search words: minimum withdrawal; withdraw limit; payout at least 100; validation withdraw; cash out rule

<!-- made by _build/build.py, edits here are lost -->
