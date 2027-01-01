# Draw the training-loss curve automatically

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

The first project proposal names an "automatically rendered training-loss curve". The SRS (9.3) only asks for the values, and the studio shows the latest one. This keeps every value it finds in the log and draws a line for each loss.

## frontend/src/features/jobs/transcript.js

### 1. Make room for the history

**Find** · [open line 14](../../../frontend/src/features/jobs/transcript.js#L14)

```js
  return { rows: [], metrics: {}, pending: {}, cursor: 0, training: false }
```

**Replace it with**

```js
  return { rows: [], metrics: {}, history: {}, pending: {}, cursor: 0, training: false }
```

### 2. Keep the history between pages of the log

**Find** · [open line 21](../../../frontend/src/features/jobs/transcript.js#L21)

```js
    pending: { ...previous.pending } }
```

**Replace it with**

```js
    pending: { ...previous.pending }, history: { ...previous.history } }
```

### 3. Remember every value, not only the last one

**Find** · [open line 30](../../../frontend/src/features/jobs/transcript.js#L30)

```js
      log.metrics[key] = { value, index }
```

**Add below** (paste at the start of the line **after** it)

```js
      log.history[key] = [...(log.history[key] || []), parseFloat(value)]
```

## frontend/src/features/jobs/LossChart.jsx

### 4. Create this new file

**New file** `frontend/src/features/jobs/LossChart.jsx`

```jsx
const W = 640, H = 220, LEFT = 46, BOTTOM = 22, TOP = 10
const COLORS = ['var(--accent)', 'var(--warn)', 'var(--success)', 'var(--danger)']

// history = { loss: [2.1, 1.8, ...], val_loss: [...], accuracy: [...] }
export default function LossChart({ history, show = 'loss', title = 'Training loss' }) {
  const series = Object.entries(history).filter(([name, values]) => name.includes(show) && values.length > 1)
  if (!series.length) return null
  const all = series.flatMap(([, values]) => values)
  const max = Math.max(...all), min = Math.min(...all)
  const range = max - min || 1
  const x = (i, count) => LEFT + (i / (count - 1)) * (W - LEFT - 10)
  const y = (v) => TOP + (1 - (v - min) / range) * (H - TOP - BOTTOM)
  return (
    <div className="panel-body">
      <div className="between wrap">
        <h3 style={{ fontSize: 14 }}>{title}</h3>
        <span className="row gap-sm wrap">{series.map(([name, values], i) => (
          <small key={name} style={{ color: COLORS[i % COLORS.length] }}>■ {name} {values[values.length - 1]}</small>
        ))}</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label={title}>
        {[max, (max + min) / 2, min].map((v) => (
          <g key={v}>
            <line x1={LEFT} x2={W - 10} y1={y(v)} y2={y(v)} className="chart-grid" />
            <text x={LEFT - 6} y={y(v) + 4} textAnchor="end" className="chart-tick">{v.toFixed(2)}</text>
          </g>
        ))}
        {series.map(([name, values], i) => (
          <polyline key={name} fill="none" strokeWidth="2" stroke={COLORS[i % COLORS.length]}
            points={values.map((v, n) => `${x(n, values.length)},${y(v)}`).join(' ')} />
        ))}
        <text x={LEFT} y={H - 4} className="chart-tick">1</text>
        <text x={W - 10} y={H - 4} textAnchor="end" className="chart-tick">{Math.max(...series.map(([, v]) => v.length))} reports</text>
      </svg>
    </div>
  )
}
```

## frontend/src/features/jobs/Terminal.jsx

### 5. Import it

**Find** · [open line 5](../../../frontend/src/features/jobs/Terminal.jsx#L5)

```jsx
import { appendPage, emptyLog } from './transcript'
```

**Add below** (paste at the start of the line **after** it)

```jsx
import LossChart from './LossChart'
```

### 6. Read the history

**Find** · [open line 53](../../../frontend/src/features/jobs/Terminal.jsx#L53)

```jsx
  const { rows, metrics, caughtUp, error } = useLog(id, live)
```

**Replace it with**

```jsx
  const { rows, metrics, history, caughtUp, error } = useLog(id, live)
```

### 7. Draw the chart

**Find** · [open line 116](../../../frontend/src/features/jobs/Terminal.jsx#L116)

```jsx
      {Object.keys(metrics).length > 0 && (
```

**Add above** (paste at the start of the found line)

```jsx
      <LossChart history={history} />
```

## Check it

Open the `bert-classifier` job. Two lines go down. For a live chart, open `live-resnet-demo` while `demo_data.py --live` runs.

## Change it for another question

Accuracy chart: add a second line `<LossChart history={history} show="acc" title="Accuracy" />`.

## How to explain it

The training script only prints text. `transcript.js` finds `name=number` pairs with a regular expression, for known names such as loss, val_loss, accuracy and lr. The chart is plain SVG: each value becomes an x,y point and `<polyline>` joins them, so no chart library is needed.

---

Search words: loss chart; loss curve; training graph; plot loss; accuracy graph; chart; visualization; metrics history; line chart

<!-- made by _build/build.py, edits here are lost -->
