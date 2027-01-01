# Refuse nodes that are too small

[Index](../00%20INDEX.md) · F12 Hardware Verification · API · Backend · Frontend

New nodes need at least 6 GB VRAM and 8 GB RAM. Existing nodes stay.

## backend/schemas.py

### 1. Raise the minimum for VRAM

**Find** · [open line 46](../../../backend/schemas.py#L46)

```python
    vram_gb: int = Field(gt=0, le=256)
```

**Replace it with**

```python
    vram_gb: int = Field(ge=6, le=256)
```

### 2. Raise the minimum for RAM

**Find** · [open line 49](../../../backend/schemas.py#L49)

```python
    system_ram_gb: int = Field(gt=0, le=4096)
```

**Replace it with**

```python
    system_ram_gb: int = Field(ge=8, le=4096)
```

## frontend/src/features/marketplace/NodeForm.jsx

### 3. Let the check use a minimum

**Find** · [open line 16](../../../frontend/src/features/marketplace/NodeForm.jsx#L16)

```jsx
  const int = (k, max, label) => {
    const n = Number(v[k])
    if (!Number.isInteger(n) || n < 1 || n > max) e[k] = `${label} must be a whole number between 1 and ${max}.`
  }
```

**Replace it with**

```jsx
  const int = (k, max, label, min = 1) => {
    const n = Number(v[k])
    if (!Number.isInteger(n) || n < min || n > max) e[k] = `${label} must be a whole number between ${min} and ${max}.`
  }
```

### 4. Set the minimum for VRAM

**Find** · [open line 22](../../../frontend/src/features/marketplace/NodeForm.jsx#L22)

```jsx
  int('vram_gb', 256, 'VRAM')
```

**Replace it with**

```jsx
  int('vram_gb', 256, 'VRAM', 6)
```

### 5. Set the minimum for RAM

**Find** · [open line 24](../../../frontend/src/features/marketplace/NodeForm.jsx#L24)

```jsx
  int('system_ram_gb', 4096, 'System RAM')
```

**Replace it with**

```jsx
  int('system_ram_gb', 4096, 'System RAM', 8)
```

## Change it for another question

`NodeUpdate` still allows smaller values, so a host can edit an old small node. Change it there too if the examiner wants the rule for edits.

---

Search words: minimum vram; minimum requirements; only 8 GB or more; reject small gpu; validation rule; entry requirement

<!-- made by _build/build.py, edits here are lost -->
