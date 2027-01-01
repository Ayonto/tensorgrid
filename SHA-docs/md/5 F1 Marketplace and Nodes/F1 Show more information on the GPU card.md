# Show more information on the GPU card

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · Frontend

The API already sends free disk and Python versions. This only displays them.

## frontend/src/features/marketplace/Marketplace.jsx

### 1. Add a line to the card

**Find** · [open line 36](../../../frontend/src/features/marketplace/Marketplace.jsx#L36)

```jsx
      <div className="gpu-meta">
```

**Add above** (paste at the start of the found line)

```jsx
      <div className="gpu-meta">
        <span>Disk: <b>{node.free_disk_gb ? `${node.free_disk_gb} GB` : 'not set'}</b></span>
        <span>Python: <b>{node.python_versions.join(', ')}</b></span>
      </div>
```

## Check it

Every card shows disk and Python versions.

## Change it for another question

Fields you can show: `gpu_model, vram_gb, cpu_model, cpu_cores, system_ram_gb, free_disk_gb, python_versions, hourly_rate, temperature_limit_c, cuda_version, driver_version, sessions_count, interrupted_count, host_reliability, host_sessions, created_at, host_name`.

Something not in this list must first be added to `_serialize` in nodes.py AND to `NodePublic` in schemas.py.

---

Search words: show disk on card; show python versions on card; add information to card; display another field

<!-- made by _build/build.py, edits here are lost -->
