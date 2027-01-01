# Change when the "ending soon" warning appears

[Index](../00%20INDEX.md) · F11 Rentals and Pricing · Frontend

The warning with the extend button (SRS 7.5) appears 5 minutes before the end. This makes it 15 minutes. The number 300 is in seconds.

## frontend/src/features/wallet/Escrow.jsx

### 1. Write the time in one place

**Find** · [open line 7](../../../frontend/src/features/wallet/Escrow.jsx#L7)

```jsx
const Escrow = createContext(null)
```

**Add above** (paste at the start of the found line)

```jsx
const WARN_MINUTES = 15
```

### 2. Use it for the warning

**Find** · [open line 53](../../../frontend/src/features/wallet/Escrow.jsx#L53)

```jsx
  const ending = holds.filter(h => h.seconds > 0 && h.seconds <= 300)
```

**Replace it with**

```jsx
  const ending = holds.filter(h => h.seconds > 0 && h.seconds <= WARN_MINUTES * 60)
```

### 3. Change the text

**Find** · [open line 60](../../../frontend/src/features/wallet/Escrow.jsx#L60)

```jsx
Five minutes or less remaining on {hold.gpu} #{hold.id}.{' '}
```

**Replace it with**

```jsx
{Math.ceil(hold.seconds / 60)} min remaining on {hold.gpu} #{hold.id}.{' '}
```

### 4. Use it for the countdown colour

**Find** · [open line 141](../../../frontend/src/features/wallet/Escrow.jsx#L141)

```jsx
  return <small className={s <= 300 ? 'time-warning' : 'muted'} title={'Ends ' + dateTime(hold.ends_at)}>
```

**Replace it with**

```jsx
  return <small className={s <= WARN_MINUTES * 60 ? 'time-warning' : 'muted'} title={'Ends ' + dateTime(hold.ends_at)}>
```

### 5. Use it for the text beside it

**Find** · [open line 142](../../../frontend/src/features/wallet/Escrow.jsx#L142)

```jsx
(s <= 300 ? ' · Ending soon' : '')}
```

**Replace it with**

```jsx
(s <= WARN_MINUTES * 60 ? ' · Ending soon' : '')}
```

## Check it

The practice rental has 7 hours left. Set `WARN_MINUTES = 480` for a moment to see it.

---

Search words: warn 15 minutes before; rental ending soon; time warning; reminder; extend warning; countdown colour

<!-- made by _build/build.py, edits here are lost -->
