# Limit how many estimates a user can run

[Index](../00%20INDEX.md) · F4 AI Estimation · API · Backend

Each user can run 5 estimates per minute. The sixth gets a clear message.

## backend/routers/estimate.py

### 1. Import the clock and keep a list per user

**Find** · [open line 11](../../../backend/routers/estimate.py#L11)

```python
import json
import math
```

**Replace it with**

```python
import json
import math
import time
```

### 2. Create the store

**Find** · [open line 29](../../../backend/routers/estimate.py#L29)

```python
NO_ESTIMATE = "No estimate could be produced"
```

**Add below** (paste at the start of the line **after** it)

```python

MAX_PER_MINUTE = 5
_recent: dict[int, list[float]] = {}        # user id -> times of the last estimates


def check_rate(user_id: int) -> None:
    now = time.time()
    _recent[user_id] = [t for t in _recent.get(user_id, []) if now - t < 60]
    if len(_recent[user_id]) >= MAX_PER_MINUTE:
        raise HTTPException(status_code=429, detail="You can run 5 estimates per minute. Please wait a moment.")
    _recent[user_id].append(now)
```

### 3. Call it first

**Find** · [open line 139](../../../backend/routers/estimate.py#L139)

```python
def estimate(payload: EstimateRequest, _: User = Depends(get_current_user)):
```

**Replace it with**

```python
def estimate(payload: EstimateRequest, user: User = Depends(get_current_user)):
    check_rate(user.id)
```

## Check it

Press Estimate six times within a minute.

## How to explain it

The times are kept in memory, so they are lost on restart and not shared between servers. With several servers I would use a database table or Redis. We run one worker, so this is enough.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f4_estimate.py`.

---

Search words: rate limit; too many requests; 5 per minute; protect API quota; 429

<!-- made by _build/build.py, edits here are lost -->
