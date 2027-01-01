# Add pages (Previous / Next) to the marketplace

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Frontend

Shows 6 GPUs per page with Previous and Next buttons. Only the frontend changes.

## frontend/src/features/marketplace/Marketplace.jsx

### 1. Choose the page size

**Find** · [open line 9](../../../frontend/src/features/marketplace/Marketplace.jsx#L9)

```jsx
const VRAM_STEPS = [8, 16, 24, 48]
```

**Add above** (paste at the start of the found line)

```jsx
const PAGE_SIZE = 6
```

### 2. Remember the current page

**Find** · [open line 63](../../../frontend/src/features/marketplace/Marketplace.jsx#L63)

```jsx
  const [estimating, setEstimating] = useState(false)
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const [page, setPage] = useState(0)
```

### 3. Work out which GPUs belong on this page

**Find** · [open line 79](../../../frontend/src/features/marketplace/Marketplace.jsx#L79)

```jsx
  const available = ready?.length ?? 0
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const pages = Math.max(1, Math.ceil((nodes?.length || 0) / PAGE_SIZE))
  const current = Math.min(page, pages - 1)
  const shown = (nodes || []).slice(current * PAGE_SIZE, (current + 1) * PAGE_SIZE)
```

### 4. Draw only this page

**Find** · [open line 148](../../../frontend/src/features/marketplace/Marketplace.jsx#L148)

```jsx
              {nodes.map((n) => <GpuCard key={n.id} node={n} mine={n.host_id === user.id} />)}
            </div>
          )}
```

**Replace it with**

```jsx
              {shown.map((n) => <GpuCard key={n.id} node={n} mine={n.host_id === user.id} />)}
            </div>
          )}
          {pages > 1 && (
            <div className="between" style={{ marginTop: 16 }}>
              <button className="btn btn-outline btn-sm" disabled={current === 0} onClick={() => setPage(current - 1)}>Previous</button>
              <span className="muted">Page {current + 1} of {pages}</span>
              <button className="btn btn-outline btn-sm" disabled={current === pages - 1} onClick={() => setPage(current + 1)}>Next</button>
            </div>
          )}
```

## Check it

Click Next. The last 2 of the 8 practice GPUs appear.

## Change it for another question

If you are asked to do it in the backend, use the recipe "Add limit and offset to the API".

---

Search words: pagination; pages; next previous; show 6 per page; load more; limit items per page

<!-- made by _build/build.py, edits here are lost -->
