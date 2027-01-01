# Add a time range and keep the history longer

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · API · Backend · Frontend

Adds the buttons "3 h" and "3 days". Reports are deleted after 24 hours, so the server must keep them longer too.

## backend/node_health.py

### 1. Keep three days of reports

**Find** · [open line 27](../../../backend/node_health.py#L27)

```python
KEEP_HOURS = 24
```

**Replace it with**

```python
KEEP_HOURS = 72
```

## backend/routers/telemetry.py

### 2. Allow the longer period

**Find** · [open line 223](../../../backend/routers/telemetry.py#L223)

```python
                   minutes: int = Query(default=30, ge=5, le=1440)):
```

**Replace it with**

```python
                   minutes: int = Query(default=30, ge=5, le=4320)):
```

## frontend/src/features/telemetry/Telemetry.jsx

### 3. Add the buttons

**Find** · [open line 9](../../../frontend/src/features/telemetry/Telemetry.jsx#L9)

```jsx
const RANGES = [[15, '15 min'], [60, '1 h'], [360, '6 h'], [1440, '24 h']]
```

**Replace it with**

```jsx
const RANGES = [[15, '15 min'], [60, '1 h'], [180, '3 h'], [360, '6 h'], [1440, '24 h'], [4320, '3 days']]
```

## How to explain it

One report every 10 seconds is 8,640 rows per node and day. That is why old rows are deleted, and why one answer never has more than 240 points.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f5_telemetry.py::test_old_reports_are_pruned`.

---

Search words: 3 hours; 7 days history; keep telemetry longer; change range; retention; last week

<!-- made by _build/build.py, edits here are lost -->
