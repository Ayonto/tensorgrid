# Add an on/off filter (verified GPUs only), frontend only

[Index](../00%20INDEX.md) · F12 Hardware Verification · Frontend

A switch that hides GPUs which are not verified. The data is already in the browser, so only one file changes.

## frontend/src/features/marketplace/Marketplace.jsx

### 1. Starting value

**Find** · [open line 16](../../../frontend/src/features/marketplace/Marketplace.jsx#L16)

```jsx
const DEFAULTS = { q: '', minVram: null, maxPrice: '', onlineOnly: false, sort: 'price_asc' }
```

**Replace it with**

```jsx
const DEFAULTS = { q: '', minVram: null, maxPrice: '', onlineOnly: false, verifiedOnly: false, sort: 'price_asc' }
```

### 2. Filter the list

**Find** · [open line 78](../../../frontend/src/features/marketplace/Marketplace.jsx#L78)

```jsx
  const nodes = f.onlineOnly ? ready : listings
```

**Replace it with**

```jsx
  const nodes = (f.onlineOnly ? ready : listings)?.filter((n) => !f.verifiedOnly || n.verification_status === 'verified')
```

### 3. Draw the switch

**Find** · [open line 124](../../../frontend/src/features/marketplace/Marketplace.jsx#L124)

```jsx
            <div className="section-title">Availability</div>
```

**Add below** (paste at the start of the line **after** it)

```jsx
            <div className="between" style={{ fontSize: 13, marginBottom: 12 }}>
              <span>Verified only</span>
              <Switch on={f.verifiedOnly} onChange={set('verifiedOnly')} label="Verified only" />
            </div>
```

## Check it

Turn the switch on. The unverified RTX 3060 disappears.

## Change it for another question

Hide my own nodes: `.filter((n) => !f.hideMine || n.host_id !== user.id)`.

Only instant rental: `.filter((n) => !f.instantOnly || n.auto_accept)`.

## How to explain it

`useState` holds the filter values. When the switch changes, React runs the component again and `filter()` builds the new list. No new API call is needed.

---

Search words: verified only; toggle filter; switch filter; hide my own nodes; filter without changing backend; checkbox filter

<!-- made by _build/build.py, edits here are lost -->
