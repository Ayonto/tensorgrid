# Use a formula when Gemini is not available

[Index](../00%20INDEX.md) · F4 AI Estimation · Backend

**This goes against SRS 4.3**, which says to show no numbers when Gemini fails. Use it only if somebody asks for a backup, and say that it changes the requirement.

Instead of an error, the API calculates a simple estimate itself. This is also useful if the exam room has no internet or the free quota is used up.

## backend/routers/estimate.py

### 1. Add the formula

**Find** · [open line 138](../../../backend/routers/estimate.py#L138)

```python
@router.post("", response_model=EstimateOut, summary="Estimate VRAM and system RAM for a planned run (advisory)")
```

**Add above** (paste at the start of the found line)

```python
BYTES_PER_PARAMETER = {"fp32": 4, "fp16": 2, "bf16": 2, "int8": 1, "int4": 0.5}


def formula_estimate(req: EstimateRequest) -> dict:
    """Rough numbers without AI: weights + gradients + optimizer state + activations."""
    weights = req.parameters_millions * BYTES_PER_PARAMETER[req.precision] / 1000      # GB
    trainable = {"inference": 0, "lora": 0.02}.get(req.task, 1)
    gradients = weights * trainable
    optimizer = (req.parameters_millions * 8 / 1000 * trainable) if req.optimizer in ("adam", "adamw") else 0
    size = (req.sequence_length or 0) / 512 or (req.image_size or 224) / 224
    activations = weights * 0.05 * req.batch_size * size * (0.4 if req.gradient_checkpointing else 1)
    parts = {"weights_gb": weights, "gradients_gb": gradients, "optimizer_gb": optimizer, "activations_gb": activations}
    vram = sum(parts.values()) + 1                                                     # 1 GB for CUDA
    return {"vram_gb": round(vram, 1), "system_ram_gb": round(max(8, weights * 2 + 4), 1),
            "breakdown": {k: round(v, 1) for k, v in parts.items()}, "confidence": "low",
            "assumptions": ["Calculated with a simple formula because the AI service was unavailable."]}


```

### 2. Use it when Gemini fails

**Find** · [open line 142](../../../backend/routers/estimate.py#L142)

```python
    except EstimateUnavailable as e:
        raise HTTPException(status_code=e.status, detail=e.message)
    return {**result, "advisory": True, "model": config.GEMINI_MODEL,
```

**Replace it with**

```python
        source = config.GEMINI_MODEL
    except EstimateUnavailable:
        result, source = formula_estimate(payload), "formula"
    return {**result, "advisory": True, "model": source,
```

## Check it

Empty `GEMINI_API_KEY` in the terminal (`$env:GEMINI_API_KEY=''`), restart the backend, and run an estimate. The old tests expect an error in this case, so they will fail after this change. That is expected.

## How to explain it

Weights = parameters × bytes per parameter (fp16 is 2 bytes). Training also stores gradients (same size) and Adam keeps two extra fp32 values per parameter (8 bytes). Activations grow with the batch size.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f4_estimate.py`.

---

Search words: gemini not working; AI fails; offline; fallback; quota finished; without AI; manual formula; no internet

<!-- made by _build/build.py, edits here are lost -->
