# Warn when the GPU is too hot

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

A warning above 75 °C, and a red bar when a gauge is above 90%.

## frontend/src/features/jobs/StudioPanels.jsx

### 1. Show the warning

**Find** · [open line 70](../../../frontend/src/features/jobs/StudioPanels.jsx#L70)

```jsx
          <Gauge title="GPU usage" value={sample.gpu_util_pct} />
```

**Add above** (paste at the start of the found line)

```jsx
          {sample.gpu_temp_c >= HOT_C && <Alert kind="warn">The GPU is hot: {number.format(sample.gpu_temp_c)}°C (limit {HOT_C}°C).</Alert>}
```

### 2. Choose the limit

**Find** · [open line 8](../../../frontend/src/features/jobs/StudioPanels.jsx#L8)

```jsx
const amount = value => value == null ? '—' : bdt(value)
```

**Add below** (paste at the start of the line **after** it)

```jsx
const HOT_C = 75
```

### 3. Turn a full bar red

**Find** · [open line 53](../../../frontend/src/features/jobs/StudioPanels.jsx#L53)

```jsx
      <div className="meter" aria-hidden="true">
```

**Replace it with**

```jsx
      <div className={'meter' + (usage > 90 ? ' err' : usage > 75 ? ' warn' : '')} aria-hidden="true">
```

## Check it

The practice GPU is between 62 and 79 °C. Change `HOT_C` to 60 to see the warning immediately.

---

Search words: temperature alert; warning; GPU hot; threshold; color by value; VRAM almost full

<!-- made by _build/build.py, edits here are lost -->
