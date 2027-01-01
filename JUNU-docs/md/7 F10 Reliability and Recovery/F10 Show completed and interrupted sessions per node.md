# Show completed and interrupted sessions per node

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · Frontend

The API already sends both counters. This adds a column to My Nodes, so a host sees which machine causes the interruptions.

## frontend/src/features/marketplace/MyNodes.jsx

### 1. Add the heading

**Find** · [open line 76](../../../frontend/src/features/marketplace/MyNodes.jsx#L76)

```jsx
<th>Rate</th><th>Status</th>
```

**Replace it with**

```jsx
<th>Rate</th><th>Sessions</th><th>Status</th>
```

### 2. Add the cell

**Find** · [open line 88](../../../frontend/src/features/marketplace/MyNodes.jsx#L88)

```jsx
                    <td data-label="Status"><div>
                      <NodeStatus node={n} />
```

**Add above** (paste at the start of the found line)

```jsx
                    <td data-label="Sessions"><div>
                      <span className="num">{n.sessions_count - n.interrupted_count} completed</span>
                      <div className="help" style={{ color: n.interrupted_count ? 'var(--err)' : undefined }}>{n.interrupted_count} interrupted</div>
                    </div></td>
```

---

Search words: sessions per node; interrupted count; host statistics; reliability of one node; my nodes column

<!-- made by _build/build.py, edits here are lost -->
