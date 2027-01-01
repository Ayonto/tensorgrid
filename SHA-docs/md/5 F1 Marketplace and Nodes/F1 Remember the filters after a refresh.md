# Remember the filters after a refresh

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Frontend

Saves the chosen filters in the browser (localStorage) and loads them next time.

## frontend/src/features/marketplace/Marketplace.jsx

### 1. Load saved filters at the start

**Find** · [open line 61](../../../frontend/src/features/marketplace/Marketplace.jsx#L61)

```jsx
  const [f, setF] = useState(DEFAULTS)
```

**Replace it with**

```jsx
  const [f, setF] = useState(() => {
    try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem('tg_filters')) } } catch { return DEFAULTS }
  })
  useEffect(() => { localStorage.setItem('tg_filters', JSON.stringify(f)) }, [f])
```

## Check it

Choose 48 GB, press F5, and the filter is still on.

## How to explain it

`useEffect` runs after every change of `f` and saves it. localStorage keeps text only, so the object is converted with `JSON.stringify`.

---

Search words: keep filters after refresh; localStorage; save user preference; remember choice

<!-- made by _build/build.py, edits here are lost -->
