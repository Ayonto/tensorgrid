# Change when a node or a job counts as lost

[Index](../00%20INDEX.md) · F10 Reliability and Recovery · Backend

A node is unreachable after 3 missed reports of 10 seconds. A job is interrupted when its worker does not answer for 45 seconds. This changes the values to 5 reports and 60 seconds.

## backend/config.py

### 1. Wait for more missed reports

**Find** · [open line 29](../../../backend/config.py#L29)

```python
AGENT_MISSED_REPORTS: int = int(os.getenv("AGENT_MISSED_REPORTS", "3"))
```

**Replace it with**

```python
AGENT_MISSED_REPORTS: int = int(os.getenv("AGENT_MISSED_REPORTS", "5"))
```

## backend/job_execution.py

### 2. Wait longer for the worker of a running job

**Find** · [open line 13](../../../backend/job_execution.py#L13)

```python
CONTACT_TIMEOUT = timedelta(seconds=45)
```

**Replace it with**

```python
CONTACT_TIMEOUT = timedelta(seconds=60)
```

## Change it for another question

If `AGENT_MISSED_REPORTS` is written in `backend/.env`, that value wins over the code.

## How to explain it

A short time finds problems faster, but a small network problem then ends a paid rental. A long time is safer, but the researcher waits longer before recovery can start. Billing always stops at the last received report, so waiting longer never costs more.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f5_telemetry.py`, `test_f7_billing.py::test_five_hour_rental_disconnect_after_three_hours`.

---

Search words: unreachable after; missed heartbeats; timeout; 5 missed reports; detect disconnection; lost contact; offline time

<!-- made by _build/build.py, edits here are lost -->
