# Add another chart (VRAM) to Telemetry

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · Frontend

The page draws four charts. The report already contains the VRAM values, so a fifth chart needs two small edits.

## frontend/src/features/telemetry/Telemetry.jsx

### 1. Calculate the percentage

**Find** · [open line 129](../../../frontend/src/features/telemetry/Telemetry.jsx#L129)

```jsx
  const ramPct = history.map((p) => ({ t: p.t, v: (100 * p.ram_used_gb) / p.ram_total_gb }))
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const vramPct = history.map((p) => ({ t: p.t, v: (100 * p.vram_used_gb) / p.vram_total_gb }))
```

### 2. Draw the chart

**Find** · [open line 170](../../../frontend/src/features/telemetry/Telemetry.jsx#L170)

```jsx
                <LineChart title="System RAM" unit="%" yMax={100} points={ramPct} {...chart} />
```

**Add below** (paste at the start of the line **after** it)

```jsx
                <LineChart title="VRAM" unit="%" yMax={100} points={vramPct} {...chart} />
```

## Change it for another question

In GB and not percent: `points={series('vram_used_gb')}`, `unit=" GB"`, `yMax={node.vram_gb}`, `digits={1}`.

## How to explain it

`LineChart` is our own SVG component. It gets points with a time and a value, and breaks the line where the worker stopped reporting.

---

Search words: vram chart; new graph; memory usage over time; line chart; show more telemetry; plot

<!-- made by _build/build.py, edits here are lost -->
