# Change how often nodes report and when they count as offline

[Index](../00%20INDEX.md) · F5 Worker and Telemetry · Backend

Two settings decide it: a report every 10 seconds, and offline after 3 missed reports (30 seconds). The worker reads the interval from the server's answer, so the worker does not change.

## backend/config.py

### 1. Report every 5 seconds

**Find** · [open line 28](../../../backend/config.py#L28)

```python
AGENT_REPORT_SECONDS: int = int(os.getenv("AGENT_REPORT_SECONDS", "10"))
```

**Replace it with**

```python
AGENT_REPORT_SECONDS: int = int(os.getenv("AGENT_REPORT_SECONDS", "5"))
```

### 2. Offline after 4 missed reports

**Find** · [open line 29](../../../backend/config.py#L29)

```python
AGENT_MISSED_REPORTS: int = int(os.getenv("AGENT_MISSED_REPORTS", "3"))
```

**Replace it with**

```python
AGENT_MISSED_REPORTS: int = int(os.getenv("AGENT_MISSED_REPORTS", "4"))
```

## Change it for another question

If `AGENT_REPORT_SECONDS` is written in `backend/.env`, that value wins over the code.

## How to explain it

The same time decides about billing: a rental ends when the node has been silent longer than this. A very short time would end rentals because of a small network problem.

This changes old behaviour on purpose, so some old automatic tests can fail afterwards: `test_f5_telemetry.py::test_first_report_brings_node_online_and_records_versions`, `test_f5_telemetry.py::test_missed_reports_mark_node_offline`.

---

Search words: report interval; heartbeat every 5 seconds; offline after; missed reports; timeout; faster update

<!-- made by _build/build.py, edits here are lost -->
