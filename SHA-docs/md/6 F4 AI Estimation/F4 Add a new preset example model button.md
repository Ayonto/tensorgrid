# Add a new preset (example model) button

[Index](../00%20INDEX.md) · F4 AI Estimation · Frontend

A button that fills the form for another known model.

## frontend/src/features/marketplace/EstimateResources.jsx

### 1. Add one line to the list

**Find** · [open line 10](../../../frontend/src/features/marketplace/EstimateResources.jsx#L10)

```jsx
const PRESETS = [
```

**Add below** (paste at the start of the line **after** it)

```jsx
  { label: 'GPT-2', model_name: 'GPT-2 small', architecture: 'transformer', task: 'fine_tuning', parameters_millions: 124, sequence_length: 1024, batch_size: 8, precision: 'fp16' },
```

## Check it

Click GPT-2. The form fills itself.

---

Search words: add preset; GPT-2; YOLO; example model; quick fill button

<!-- made by _build/build.py, edits here are lost -->
