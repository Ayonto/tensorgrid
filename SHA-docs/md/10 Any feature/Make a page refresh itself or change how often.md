# Make a page refresh itself, or change how often

[Index](../00%20INDEX.md) · Any feature · Frontend

`useSnapshot(paths, milliseconds)` loads data again and again. This changes the marketplace to every 5 seconds and adds a Refresh button with the time.

## frontend/src/features/marketplace/Marketplace.jsx

### 1. Show the button

**Find** · [open line 95](../../../frontend/src/features/marketplace/Marketplace.jsx#L95)

```jsx
      <div className="sidebar-layout">
```

**Add above** (paste at the start of the found line)

```jsx
      <div className="between" style={{ marginBottom: 12 }}>
        <span className="muted">Updated {new Date().toLocaleTimeString()}</span>
        <button className="btn btn-outline btn-sm" onClick={refreshNow}>Refresh</button>
      </div>
```

### 2. Use a shorter time and a second list of numbers

**Find** · [open line 79](../../../frontend/src/features/marketplace/Marketplace.jsx#L79)

```jsx
  const available = ready?.length ?? 0
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const { reload: refreshNow } = useSnapshot(['/nodes'], 5000)
```

## How to explain it

Polling means asking the server again after some time. `useSnapshot` uses `setTimeout` and stops it with `clearTimeout` when the user leaves the page.

---

Search words: auto refresh; live update; refresh button; every 10 seconds; polling; setInterval; last updated

<!-- made by _build/build.py, edits here are lost -->
