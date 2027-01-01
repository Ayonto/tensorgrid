# Add a "Copy log" button

[Index](../00%20INDEX.md) · F9 Training Studio · Frontend

Copies all log text with the existing CopyButton component.

## frontend/src/features/jobs/Terminal.jsx

### 1. Import the button

**Find** · [open line 4](../../../frontend/src/features/jobs/Terminal.jsx#L4)

```jsx
import { Alert } from '../../core/ui'
```

**Replace it with**

```jsx
import { Alert, CopyButton } from '../../core/ui'
```

### 2. Show it

**Find** · [open line 88](../../../frontend/src/features/jobs/Terminal.jsx#L88)

```jsx
        <button className="btn btn-outline btn-sm actions" disabled={!rows.length || !caughtUp || !!error}
```

**Add above** (paste at the start of the found line)

```jsx
        {rows.length > 0 && <CopyButton label="Copy log" text={rows.map(row => row.text).join('\n')} />}
```

---

Search words: copy logs; copy to clipboard; share log

<!-- made by _build/build.py, edits here are lost -->
