# Recommend 20% extra VRAM for safety

[Index](../00%20INDEX.md) · F4 AI Estimation · API · Backend · Frontend

If Gemini says 10 GB, the button suggests GPUs with at least 12 GB.

## backend/routers/estimate.py

### 1. Choose the margin

**Find** · [open line 27](../../../backend/routers/estimate.py#L27)

```python
MAX_RAM_GB = 8192
```

**Add below** (paste at the start of the line **after** it)

```python
SAFETY_MARGIN = 1.2       # recommend 20% more VRAM than the estimate
```

### 2. Use it

**Find** · [open line 145](../../../backend/routers/estimate.py#L145)

```python
            "suggested_min_vram_gb": max(1, math.ceil(result["vram_gb"]))}
```

**Replace it with**

```python
            "suggested_min_vram_gb": max(1, math.ceil(result["vram_gb"] * SAFETY_MARGIN))}
```

## frontend/src/features/marketplace/EstimateResources.jsx

### 3. Explain it to the user

**Find** · [open line 89](../../../frontend/src/features/marketplace/EstimateResources.jsx#L89)

```jsx
        Actual memory use depends on your code, framework version and data. Leave some headroom.
```

**Replace it with**

```jsx
        Actual memory use depends on your code, framework version and data. The suggested size includes 20% headroom.
```

## Check it

Run an estimate. The button number is 20% above the VRAM number, rounded up. An old test expects the number without the margin, so that one test needs the new value.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f4_estimate.py`.

---

Search words: safety margin; headroom; buffer; increase suggested VRAM; change calculation

<!-- made by _build/build.py, edits here are lost -->
