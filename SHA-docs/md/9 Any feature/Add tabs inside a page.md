# Add tabs inside a page

[Index](../00%20INDEX.md) · Any feature · Frontend

Two tabs on the GPU page: Specifications and a new "Rental rules" text.

## frontend/src/features/marketplace/NodeDetail.jsx

### 1. Import useState

**Find** · [open line 1](../../../frontend/src/features/marketplace/NodeDetail.jsx#L1)

```jsx
import { Link, useParams } from 'react-router-dom'
```

**Add above** (paste at the start of the found line)

```jsx
import { useState } from 'react'
```

### 2. Add the component

**Find** · [open line 10](../../../frontend/src/features/marketplace/NodeDetail.jsx#L10)

```jsx
export default function NodeDetail() {
```

**Add above** (paste at the start of the found line)

```jsx
function InfoTabs({ node }) {
  const [tab, setTab] = useState('about')
  return (
    <div className="card">
      <div className="tabs" role="tablist" style={{ marginBottom: 14 }}>
        {[['about', 'About'], ['rules', 'Rental rules']].map(([id, label]) => (
          <button key={id} role="tab" aria-selected={tab === id} className={tab === id ? 'active' : ''} onClick={() => setTab(id)}>{label}</button>
        ))}
      </div>
      {tab === 'about' && <p>{node.gpu_model} with {node.vram_gb} GB VRAM, hosted by {node.host_name}.</p>}
      {tab === 'rules' && <ul><li>The price is locked when the rental starts.</li><li>Your files stay in your Google Drive.</li></ul>}
    </div>
  )
}

```

### 3. Show it

**Find** · [open line 93](../../../frontend/src/features/marketplace/NodeDetail.jsx#L93)

```jsx
          <div className="card stack">
            <div className="section-title">Node reputation</div>
```

**Add above** (paste at the start of the found line)

```jsx
          <InfoTabs node={node} />
```

## How to explain it

`{tab === 'about' && <p>…</p>}` means: if the left side is true, draw the right side.

---

Search words: tabs; switch view; sections; show hide; toggle content; conditional rendering

<!-- made by _build/build.py, edits here are lost -->
