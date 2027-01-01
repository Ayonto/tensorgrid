# Add a new input to the estimator (dataset size)

[Index](../00%20INDEX.md) · F4 AI Estimation · API · Backend · Frontend

A new optional box whose value is checked, sent to the API and added to the text that Gemini reads.

## backend/schemas.py

### 1. Accept and check the value

**Find** · [open line 474](../../../backend/schemas.py#L474)

```python
    gradient_checkpointing: bool = False
```

**Add below** (paste at the start of the line **after** it)

```python
    dataset_gb: float | None = Field(default=None, gt=0, le=100_000, description="Training data size in GB")
```

## backend/routers/estimate.py

### 2. Tell Gemini about it

**Find** · [open line 75](../../../backend/routers/estimate.py#L75)

```python
    if req.notes:
```

**Add above** (paste at the start of the found line)

```python
    if req.dataset_gb:
        lines.append(f"Dataset size: {req.dataset_gb:g} GB (affects system RAM)")
```

## frontend/src/features/marketplace/EstimateResources.jsx

### 3. Starting value

**Find** · [open line 16](../../../frontend/src/features/marketplace/EstimateResources.jsx#L16)

```jsx
const BLANK = {
```

**Add below** (paste at the start of the line **after** it)

```jsx
  dataset_gb: '',
```

### 4. Send it only if it is filled in

**Find** · [open line 54](../../../frontend/src/features/marketplace/EstimateResources.jsx#L54)

```jsx
  return body
```

**Add above** (paste at the start of the found line)

```jsx
  if (f.dataset_gb !== '') body.dataset_gb = Number(f.dataset_gb)
```

### 5. Draw the input

**Find** · [open line 169](../../../frontend/src/features/marketplace/EstimateResources.jsx#L169)

```jsx
              {field('batch_size', 'Batch size', num('batch_size', { min: 1, max: 4096, step: 1 }))}
```

**Add below** (paste at the start of the line **after** it)

```jsx
              {field('dataset_gb', 'Dataset size (GB)', num('dataset_gb', { min: 0, step: 'any' }), 'Optional')}
```

## Check it

Open Estimate resources. The new box is next to Batch size.

## How to explain it

`_describe()` turns the checked form into plain text lines, which become the prompt. The instructions to the AI are separate, in `INSTRUCTIONS`.

---

Search words: add field to estimate form; dataset size; number of epochs; number of GPUs; new input for AI; change what is sent to Gemini

<!-- made by _build/build.py, edits here are lost -->
