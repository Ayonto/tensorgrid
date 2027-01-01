# Show a score only after 5 sessions

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · Backend

A host with one session has 100% or 0% today, which says little. Now a score needs 5 sessions, and before that the page shows "New host".

## backend/routers/nodes.py

### 1. Write the number

**Find** · [open line 34](../../../backend/routers/nodes.py#L34)

```python
def _host_reputation(db: Session, host_ids: set[int]) -> dict[int, tuple[float | None, int]]:
```

**Add above** (paste at the start of the found line)

```python
MIN_SESSIONS = 5


```

### 2. Use it in the formula

**Find** · [open line 45](../../../backend/routers/nodes.py#L45)

```python
        score = round(100 * (sessions - interrupted) / sessions, 1) if sessions else None
```

**Replace it with**

```python
        score = round(100 * (sessions - interrupted) / sessions, 1) if sessions >= MIN_SESSIONS else None
```

## Change it for another question

Another formula, where an old host with many sessions wins over a new one: `100 * (sessions - interrupted + 1) / (sessions + 2)`.

My Nodes calculates its own percentage in `frontend/src/features/marketplace/MyNodes.jsx` (`Reliability`). Change it there too if the formula changes.

## How to explain it

The counters change in only one place: `settle` in `backend/billing.py` adds one session for a completed or interrupted rental, and one interruption for an interrupted one.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f8_jobs.py::test_outage_cannot_be_hidden_by_late_requests`, `test_f7_billing.py::test_marketplace_scores_completed_and_interrupted_sessions_once`.

---

Search words: minimum sessions; new host; fair score; change formula; reliability formula; calculate score; too few sessions

<!-- made by _build/build.py, edits here are lost -->
