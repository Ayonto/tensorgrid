# How the whole system works

[Index](../00%20INDEX.md) · Map

## One click, from button to database

```text
Button in React
  → api('/nodes/5', { method: 'PUT', body })        core/api.js adds the session token
  → http://localhost:5173/api/nodes/5
  → Vite proxy removes "/api" → http://localhost:8000/nodes/5
  → FastAPI: Pydantic schema checks the body, Depends() checks the user
  → SQLAlchemy changes the row → db.commit() → database
  → JSON answer → setState / reload() → React draws the page again
```

## Life of a training job

```text
draft ──launch──► queued ──worker takes it──► running ──► completed   (exit code 0)
                    │                            ├──────► failed      (Python error)
                    └──cancel──► stopped ◄───────┤ user pressed Stop
                                                 └──────► interrupted (rental ended or worker lost)
```

1. The researcher rents a GPU (F11). The job belongs to that **rental**.
2. `POST /jobs` checks the rental, the Python version, the script file in Google Drive and the worker, then saves the job as `queued` with a place in the queue.
3. The worker on the host's PC asks `GET /agent/jobs/next`. The server gives it the first waiting job and sets `running`.
4. The worker runs the script, and sends the output to `job_logs` in numbered pieces.
5. The studio page asks for the status every 2 seconds and for new log lines every 1.5 seconds.
6. At the end the worker uploads results to Drive and calls `/agent/jobs/{id}/finish`.

The server never connects to the worker. The worker always asks the server, so the host needs no open port.

## Who is online?

The worker reports every 10 seconds (`AGENT_REPORT_SECONDS`). After 3 missed reports (30 seconds) the node is shown as offline. That is why all GPUs are offline when no worker runs.

---

Search words: architecture flow diagram request lifecycle job status rental worker how it works

<!-- made by _build/build.py, edits here are lost -->
