# Show how many GPUs fit, and the cheapest one

[Index](../00%20INDEX.md) · F4 AI Estimation · Frontend

The result also shows how many listed GPUs have enough VRAM and the cheapest one.

## frontend/src/features/marketplace/EstimateResources.jsx

### 1. Import what is needed

**Find** · [open line 4](../../../frontend/src/features/marketplace/EstimateResources.jsx#L4)

```jsx
import { Alert, Switch } from '../../core/ui'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import { bdt } from '../../core/format'
import { useFetch } from '../../core/useFetch'
```

### 2. Load the GPUs that fit

**Find** · [open line 58](../../../frontend/src/features/marketplace/EstimateResources.jsx#L58)

```jsx
  const total = Math.max(r.vram_gb, 0.1)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const { data: fits } = useFetch(`/nodes?min_vram=${r.suggested_min_vram_gb}&sort=price_asc`)
```

### 3. Show the answer

**Find** · [open line 88](../../../frontend/src/features/marketplace/EstimateResources.jsx#L88)

```jsx
      <p className="help" style={{ margin: '12px 0 0' }}>
```

**Add above** (paste at the start of the found line)

```jsx
      {fits && (
        <Alert kind="info">
          {fits.length ? <>{fits.length} listed GPUs fit. Cheapest: <b>{fits[0].gpu_model}</b> at {bdt(fits[0].hourly_rate)}/hr</> : 'No listed GPU has enough VRAM.'}
        </Alert>
      )}
```

## Check it

Run an estimate. The blue box names the cheapest GPU that fits.

---

Search words: matching GPUs; recommend a node; cheapest GPU for my model; link estimate with marketplace

<!-- made by _build/build.py, edits here are lost -->
