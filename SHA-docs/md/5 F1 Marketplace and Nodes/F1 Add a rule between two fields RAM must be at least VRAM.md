# Add a rule between two fields (RAM must be at least VRAM)

[Index](../00%20INDEX.md) · F1 Marketplace and Nodes · API · Backend · Frontend

A node with less system RAM than VRAM slows training down. The first project proposal lists this "RAM-to-VRAM bottleneck validation". The SRS does not ask for it, and it is not in the code yet.

## backend/schemas.py

### 1. Check new nodes

**Find** · [open line 62](../../../backend/schemas.py#L62)

```python
class NodeUpdate(BaseModel):
```

**Add above** (paste at the start of the found line)

```python
    @model_validator(mode="after")
    def _ram_covers_vram(self):
        if self.system_ram_gb < self.vram_gb:
            raise ValueError("System RAM must be at least as large as the GPU's VRAM.")
        return self


```

## backend/routers/nodes.py

### 2. Check edited nodes

**Find** · [open line 210](../../../backend/routers/nodes.py#L210)

```python
    if before != registered(node):
```

**Add above** (paste at the start of the found line)

```python
    if node.system_ram_gb < node.vram_gb:
        raise HTTPException(status_code=422, detail="System RAM must be at least as large as the GPU's VRAM.")
```

## frontend/src/features/marketplace/NodeForm.jsx

### 3. Show the message under the field

**Find** · [open line 36](../../../frontend/src/features/marketplace/NodeForm.jsx#L36)

```jsx
  if (v.python_versions.length === 0) e.python_versions = 'Offer at least one Python version.'
```

**Add below** (paste at the start of the line **after** it)

```jsx
  if (!e.system_ram_gb && !e.vram_gb && Number(v.system_ram_gb) < Number(v.vram_gb)) {
    e.system_ram_gb = "System RAM must be at least as large as the GPU's VRAM."
  }
```

## Check it

Edit a node with 24 GB VRAM and set the RAM to 8.

## How to explain it

The frontend check is for a fast message. The backend check is the real protection. An edit can send only one field, so the edit rule is checked in `update_node`, where the old and the new values are both known.

---

Search words: RAM to VRAM bottleneck validation; validation between two fields; cross field validation; business rule; custom error message

<!-- made by _build/build.py, edits here are lost -->
