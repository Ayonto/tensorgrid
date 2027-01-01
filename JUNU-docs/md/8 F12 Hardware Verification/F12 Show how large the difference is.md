# Show how large the difference is

[Index](../00%20INDEX.md) · F12 Hardware Verification · Frontend

A mismatch of a number shows the difference under "Detected", for example "32 GiB less".

## frontend/src/features/marketplace/HardwareVerification.jsx

### 1. Calculate the difference

**Find** · [open line 26](../../../frontend/src/features/marketplace/HardwareVerification.jsx#L26)

```jsx
function Comparison({ registered, check }) {
```

**Add above** (paste at the start of the found line)

```jsx
function Difference({ name, registered, detected }) {
  if (typeof registered !== 'number' || typeof detected !== 'number' || registered === detected) return null
  const gap = Math.round(Math.abs(detected - registered) * 10) / 10
  return <div className="help" style={{ margin: 0 }}>{format(name, gap)} {detected < registered ? 'less' : 'more'} than registered</div>
}

```

### 2. Show it

**Find** · [open line 37](../../../frontend/src/features/marketplace/HardwareVerification.jsx#L37)

```jsx
        <td data-label="Detected">{format(key, reading)}</td>
```

**Replace it with**

```jsx
        <td data-label="Detected">{format(key, reading)}{mismatch && <Difference name={key} registered={registered[key]} detected={reading} />}</td>
```

---

Search words: difference; less than registered; compare numbers; how much missing; side by side; comparison column

<!-- made by _build/build.py, edits here are lost -->
