# Show similar GPUs on the GPU page

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Frontend

Lists up to 3 other GPUs with at least the same VRAM, closest in price.

## frontend/src/features/marketplace/NodeDetail.jsx

### 1. Add a small component

**Find** · [open line 10](../../../frontend/src/features/marketplace/NodeDetail.jsx#L10)

```jsx
export default function NodeDetail() {
```

**Add above** (paste at the start of the found line)

```jsx
function SimilarNodes({ node }) {
  const { data } = useSnapshot([`/nodes?min_vram=${node.vram_gb}`])
  const others = (data?.[0] || []).filter((n) => n.id !== node.id)
    .sort((a, b) => Math.abs(a.hourly_rate - node.hourly_rate) - Math.abs(b.hourly_rate - node.hourly_rate))
    .slice(0, 3)
  if (!others.length) return null
  return (
    <div className="card stack">
      <div className="section-title">Similar GPUs</div>
      {others.map((n) => (
        <div className="between" key={n.id}>
          <Link className="btn-link" to={`/marketplace/${n.id}`}>{n.gpu_model} · {n.vram_gb} GB</Link>
          <span className="num">{bdt(n.hourly_rate)}/hr</span>
        </div>
      ))}
    </div>
  )
}

```

### 2. Show it

**Find** · [open line 93](../../../frontend/src/features/marketplace/NodeDetail.jsx#L93)

```jsx
          <div className="card stack">
            <div className="section-title">Node reputation</div>
```

**Add above** (paste at the start of the found line)

```jsx
          <SimilarNodes node={node} />
```

---

Search words: similar nodes; recommended; suggestions; related items; you may also like

<!-- made by _build/build.py, edits here are lost -->
