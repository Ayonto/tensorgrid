# Report a new value from the GPU (power in watts)

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · Database · API · Backend · Frontend

One new value through the whole system: nvidia-smi → worker → API → database → page. Copy these steps for fan speed or clock speed.

## backend/models.py

### 1. Add the column

**Find** · [open line 400](../../../backend/models.py#L400)

```python
    gpu_temp_c = Column(Float, nullable=False)
```

**Add below** (paste at the start of the line **after** it)

```python
    gpu_power_w = Column(Float, nullable=True)
```

### 2. Add it to the existing table

**Run in a terminal.** The script says which database it will change, then asks you.

```powershell
cd G:\Tensorgrid\backend
python ..\MEH-docs\templates\add_column.py node_telemetry gpu_power_w FLOAT
```

## backend/schemas.py

### 3. Accept it in the report

**Find** · [open line 427](../../../backend/schemas.py#L427)

```python
    gpu_temp_c: float = Field(ge=-20, le=150)
```

**Add below** (paste at the start of the line **after** it)

```python
    gpu_power_w: float | None = Field(default=None, ge=0, le=2000)
```

## backend/routers/telemetry.py

### 4. Send it to the page

**Find** · [open line 39](../../../backend/routers/telemetry.py#L39)

```python
        "gpu_name": t.gpu_name,
```

**Replace it with**

```python
        "gpu_name": t.gpu_name, "gpu_power_w": t.gpu_power_w,
```

## agent/metrics.py

### 5. Ask nvidia-smi for it

**Find** · [open line 18](../../../agent/metrics.py#L18)

```python
GPU_QUERY = "name,utilization.gpu,memory.used,memory.total,temperature.gpu,driver_version"
```

**Replace it with**

```python
GPU_QUERY = "name,utilization.gpu,memory.used,memory.total,temperature.gpu,driver_version,power.draw"
```

### 6. Read seven values instead of six

**Find** · [open line 38](../../../agent/metrics.py#L38)

```python
    if len(fields) != 6:
        return None
    name, util, used, total, temp, driver = fields
```

**Replace it with**

```python
    if len(fields) != 7:
        return None
    name, util, used, total, temp, driver, power = fields
    try:
        watts = float(power)
    except ValueError:                      # "[N/A]" on GPUs without a power sensor
        watts = None
```

### 7. Return it

**Find** · [open line 44](../../../agent/metrics.py#L44)

```python
                "driver_version": driver}
```

**Replace it with**

```python
                "driver_version": driver, "gpu_power_w": watts}
```

### 8. Put it into the report

**Find** · [open line 119](../../../agent/metrics.py#L119)

```python
            "vram_total_gb": max(gpu["vram_total_gb"], 0.01), "gpu_temp_c": gpu["gpu_temp_c"],
```

**Add below** (paste at the start of the line **after** it)

```python
            "gpu_power_w": gpu.get("gpu_power_w"),
```

## frontend/src/features/telemetry/Telemetry.jsx

### 9. Show it

**Find** · [open line 89](../../../frontend/src/features/telemetry/Telemetry.jsx#L89)

```jsx
              <div className="between"><span className="muted">GPU detected</span><b>{t.gpu_name || '—'}</b></div>
```

**Add below** (paste at the start of the line **after** it)

```jsx
              <div className="between"><span className="muted">GPU power</span><b className="num">{t.gpu_power_w == null ? '—' : `${Math.round(t.gpu_power_w)} W`}</b></div>
```

## Check it

Practice data has no power value, so the page shows "—". Send one report yourself to see a number: [Show jobs and GPUs without a real GPU](../3%20Learn/Show%20jobs%20and%20GPUs%20without%20a%20real%20GPU.md).

## Change it for another question

Fan speed: `fan.speed` (percent). Clock: `clocks.sm` (MHz). See all names with `nvidia-smi --help-query-gpu`.

Two old tests in `agent/test_agent.py` give a pretend nvidia-smi answer with six values. Add a seventh value to them.

## How to explain it

The new field is optional. An older worker that does not send it still works, and old rows simply have no value.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `agent/test_agent.py::test_nvidia_smi_output_is_parsed`, `agent/test_agent.py::test_real_report_includes_current_inventory_and_training_disk`.

## Database

Restart the backend after changing `models.py`. On the hosted database this adds a table or column that your team and the live website share. Practise with the practice database first: [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).

---

Search words: gpu power; watts; fan speed; new metric; new sensor; add telemetry field; send another reading; clock speed

<!-- made by _build/build.py, edits here are lost -->
