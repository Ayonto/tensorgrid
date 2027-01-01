# Warn when the rental is almost over

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

A warning when less than 10 minutes remain, next to the existing Extend rental button.

## frontend/src/features/jobs/JobDetail.jsx

### 1. Show the warning

**Find** · [open line 200](../../../frontend/src/features/jobs/JobDetail.jsx#L200)

```jsx
      <Alert kind={job.status === 'failed' ? 'err' : 'info'}>{job.message}</Alert>
```

**Add above** (paste at the start of the found line)

```jsx
      <Alert kind="warn">{live && remaining > 0 && remaining < WARN_SECONDS
        && `Only ${Math.ceil(remaining / 60)} minutes left. Extend the rental or your job will be interrupted.`}</Alert>
```

### 2. Choose the limit

**Find** · [open line 11](../../../frontend/src/features/jobs/JobDetail.jsx#L11)

```jsx
const isLive = job => job?.status === 'running' || job?.status === 'queued'
```

**Add below** (paste at the start of the line **after** it)

```jsx
const WARN_SECONDS = 10 * 60
```

## Check it

Set `WARN_SECONDS` to `10 * 60 * 60` (10 hours) to see it immediately with the practice data.

---

Search words: rental ending soon; time warning; less than 10 minutes; reminder; expire

<!-- made by _build/build.py, edits here are lost -->
