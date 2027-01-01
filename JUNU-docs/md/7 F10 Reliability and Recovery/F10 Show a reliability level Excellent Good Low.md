# Show a reliability level (Excellent, Good, Low)

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · Frontend

A coloured label beside the percentage, on the marketplace card and on the GPU page.

## frontend/src/features/marketplace/Marketplace.jsx

### 1. Choose the level

**Find** · [open line 20](../../../frontend/src/features/marketplace/Marketplace.jsx#L20)

```jsx
  return <span title={`${node.host_sessions} sessions across this host's nodes`}>★ {node.host_reliability}% reliable</span>
```

**Replace it with**

```jsx
  const [level, colour] = node.host_reliability >= 95 ? ['Excellent', 'ok'] : node.host_reliability >= 80 ? ['Good', 'accent'] : ['Low', 'err']
  return <span title={`${node.host_sessions} sessions across this host's nodes`}>★ {node.host_reliability}% reliable{' '}
    <span className={`badge ${colour}`}>{level}</span></span>
```

## Change it for another question

Other badge colours: `ok` green, `accent` main colour, `busy` yellow, `err` red, `info` blue, `off` grey.

---

Search words: reliability badge; rating label; colour; excellent good poor; trust level; stars

<!-- made by _build/build.py, edits here are lost -->
