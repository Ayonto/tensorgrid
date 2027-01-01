# Add a quick Pause / Resume button to My Nodes

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Frontend

One click pauses or resumes new rentals, without opening the edit form. It uses the existing `PUT /nodes/{id}` API.

## frontend/src/features/marketplace/MyNodes.jsx

### 1. Add the click function

**Find** · [open line 44](../../../frontend/src/features/marketplace/MyNodes.jsx#L44)

```jsx
  const list = nodes || []
```

**Add above** (paste at the start of the found line)

```jsx
  const togglePause = async (n) => {
    setErr(null)
    try {
      await api(`/nodes/${n.id}`, { method: 'PUT', body: { accept_new_rentals: !n.accept_new_rentals } })
      setMsg(`${n.gpu_model} ${n.accept_new_rentals ? 'is paused.' : 'takes rentals again.'}`)
      reload()
    } catch (e) {
      setErr(e.message)
    }
  }

```

### 2. Add the button

**Find** · [open line 95](../../../frontend/src/features/marketplace/MyNodes.jsx#L95)

```jsx
                      <button className="btn btn-ghost btn-sm" onClick={() => setRemoving(n)}>Remove</button>
```

**Add above** (paste at the start of the found line)

```jsx
                      <button className="btn btn-ghost btn-sm" onClick={() => togglePause(n)}>{n.accept_new_rentals ? 'Pause' : 'Resume'}</button>
```

## Check it

Click Pause in My Nodes. The row shows "Not taking rentals".

## How to explain it

This is the normal pattern for every button: call the API, show a message, then `reload()` to read the new data. Errors go to the red Alert.

---

Search words: pause button; toggle button in table; enable disable node; quick action; new button that calls API

<!-- made by _build/build.py, edits here are lost -->
