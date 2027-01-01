# Limit how long a rental can be

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · API · Frontend

One booking can have at most 72 hours. The database rule accepts far more today.

## backend/schemas.py

### 1. Limit new rentals on the server

**Find** · [open line 219](../../../backend/schemas.py#L219)

```python
    hours: int = Field(ge=1, le=35_000_000, strict=True, description="Whole hours only")
```

**Replace it with**

```python
    hours: int = Field(ge=1, le=72, strict=True, description="Whole hours only")
```

## frontend/src/features/wallet/Escrow.jsx

### 2. Limit the page, for booking and extending

**Find** · [open line 71](../../../frontend/src/features/wallet/Escrow.jsx#L71)

```jsx
export const validHours = hours => /^[1-9]\d*$/.test(hours) && Number(hours) <= 35000000
```

**Replace it with**

```jsx
export const MAX_HOURS = 72
export const validHours = hours => /^[1-9]\d*$/.test(hours) && Number(hours) <= MAX_HOURS
```

### 3. Change the message

**Find** · [open line 95](../../../frontend/src/features/wallet/Escrow.jsx#L95)

```jsx
        <span className="err">Enter a positive whole number of hours.</span>}
```

**Replace it with**

```jsx
        <span className="err">Enter whole hours from 1 to {MAX_HOURS}.</span>}
```

## Change it for another question

At least 2 hours: write `ge=2` in the schema and `Number(hours) >= 2` in `validHours`.

The total length after extensions has its own check: `35_000_000` in `extend_rental`.

---

Search words: maximum hours; limit 24 hours; minimum hours; longest rental; validation hours; booking limit

<!-- made by _build/build.py, edits here are lost -->
