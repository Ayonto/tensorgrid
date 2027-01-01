# Limit how often Re-verify can be pressed

[Index](../00%20INDEX.md) · Hardware Verification (Junaed, SRS 12) · API · Backend

A host can ask for a new hardware check only once every 60 seconds.

## backend/routers/nodes.py

### 1. Import the time tools

**Find** · [open line 5](../../../backend/routers/nodes.py#L5)

```python
import io
```

**Add above** (paste at the start of the found line)

```python
from datetime import datetime, timedelta
```

### 2. Check the last request

**Find** · [open line 157](../../../backend/routers/nodes.py#L157)

```python
    result = check_out(request_check(db, node))
```

**Add above** (paste at the start of the found line)

```python
    recent = (db.query(NodeVerification).filter_by(node_id=node.id, reason="requested")
              .filter(NodeVerification.checked_at > datetime.utcnow() - timedelta(seconds=60)).first())
    if recent:
        raise HTTPException(status_code=429, detail="Wait one minute before asking for another check.")
```

## Check it

Press Re-verify, then call it again from http://localhost:8000/docs. The page disables the button while a check is waiting, so the second click is easier to show in Swagger.

---

Search words: cooldown; rate limit button; once per minute; prevent spam; wait before trying again

<!-- made by _build/build.py, edits here are lost -->
