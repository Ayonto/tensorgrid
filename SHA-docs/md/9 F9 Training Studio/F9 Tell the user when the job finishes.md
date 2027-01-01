# Tell the user when the job finishes

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

When a running job ends, a message appears and the browser tab title changes, so it is visible from another tab.

## frontend/src/features/jobs/JobDetail.jsx

### 1. Import useRef

**Find** · [open line 1](../../../frontend/src/features/jobs/JobDetail.jsx#L1)

```jsx
import { useCallback, useEffect, useState } from 'react'
```

**Replace it with**

```jsx
import { useCallback, useEffect, useRef, useState } from 'react'
```

### 2. Compare the old and the new status

**Find** · [open line 131](../../../frontend/src/features/jobs/JobDetail.jsx#L131)

```jsx
  const refreshError = error && <Alert>
```

**Add above** (paste at the start of the found line)

```jsx
  const previous = useRef(null)
  const status = data?.job.status
  useEffect(() => {
    if (previous.current === 'running' && status && status !== 'running') {
      setNotice(`Your job has ended: ${status}.`)
      document.title = `${status.toUpperCase()} · TensorGrid`
    }
    previous.current = status
    return () => { document.title = 'TensorGrid' }
  }, [status])
```

## Check it

With `demo_data.py --live` running, open `live-resnet-demo` and press Stop job. After about 5 seconds the message appears.

## How to explain it

`useRef` keeps a value between renders without drawing the page again. Here it holds the previous status, so the code can notice the change from running to something else.

---

Search words: notification; job finished; alert when done; browser title; sound; popup

<!-- made by _build/build.py, edits here are lost -->
