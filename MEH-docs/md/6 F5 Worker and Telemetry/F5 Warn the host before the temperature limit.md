# Warn the host before the temperature limit

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · Frontend

A yellow message when a GPU is within 5°C of its limit, and a red one when the limit is reached. It checks all nodes of the host.

## frontend/src/features/telemetry/Telemetry.jsx

### 1. Find the hot nodes

**Find** · [open line 111](../../../frontend/src/features/telemetry/Telemetry.jsx#L111)

```jsx
  const every = list.data?.report_every_seconds || 10
```

**Add below** (paste at the start of the line **after** it)

```jsx
  const WARN_BEFORE = 5
  const hot = nodes.filter((n) => n.latest && n.status !== 'offline' && n.temperature_limit_c
    && n.latest.gpu_temp_c >= n.temperature_limit_c - WARN_BEFORE)
```

### 2. Show the messages

**Find** · [open line 141](../../../frontend/src/features/telemetry/Telemetry.jsx#L141)

```jsx
      <Alert>{list.error || detail.error}</Alert>
```

**Add below** (paste at the start of the line **after** it)

```jsx
      {hot.map((n) => (
        <Alert key={n.id} kind={n.latest.gpu_temp_c >= n.temperature_limit_c ? 'err' : 'warn'}>
          {n.gpu_model} #{n.id} is at {Math.round(n.latest.gpu_temp_c)}°C. Its limit is {n.temperature_limit_c}°C.
          {n.latest.gpu_temp_c >= n.temperature_limit_c ? ' It takes no new jobs until it cools down.' : ' Check the cooling.'}
        </Alert>
      ))}
```

## Check it

The practice GPUs stay between 62 and 79°C with a limit of 83°C. Set `WARN_BEFORE = 15` for a moment to see the message.

---

Search words: temperature alert; overheating; too hot; notification; warning banner; near limit; throttled warning

<!-- made by _build/build.py, edits here are lost -->
