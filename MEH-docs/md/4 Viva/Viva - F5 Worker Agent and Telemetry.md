# Viva: F5 Worker Agent and Telemetry

[Index](../00%20INDEX.md) · Viva

**What is the worker agent?**
A Python program on the host's PC. It sends a report every 10 seconds, asks for jobs, runs them, and uploads the results.

**How does the server know which node it is?**
By the API key in the header `X-Agent-Key`. `get_agent_node` looks for the node with this key. Removed nodes lose access.

**How do you read the GPU?**
The worker runs `nvidia-smi`, the tool of the NVIDIA driver, and reads name, usage, memory and temperature. CPU and RAM come from the library `psutil`.

**What if there is no NVIDIA GPU?**
The worker sends simulated values with `simulated: true`. The page shows the label "Simulated". Such a node can never be verified or rented.

**How is the state decided?**
`state_from_report`: at or above the temperature limit it is `throttled`, with an active rental it is `busy`, otherwise `online`. Without reports it is `offline`.

**When is a node offline?**
After 3 missed reports, so 30 seconds. A background thread checks this every 10 seconds (`_watch` in `node_health.py`), even if nobody opens a page.

**What happens if a node goes offline during a rental?**
The rental is settled: billing stops at the last valid report and the rest goes back to the researcher.

**Why does the worker ask for jobs? Why does the server not send them?**
The host's PC is behind a router and has no public address. The worker can always reach the server, but not the other way round. This is called polling.

**Why not WebSockets?**
A report every 10 seconds is enough, and plain HTTP is simpler. After a lost connection, the next request just works.

**How much data is that?**
8,640 rows per node and day. We keep 24 hours and delete older rows (`prune`). One page request gets at most 240 points.

**Why does the chart have gaps?**
`LineChart` breaks the line when reports are missing, so nobody thinks the GPU was running at that time.

---

Search words: viva f5 worker agent heartbeat telemetry offline throttled busy nvidia-smi simulated question explain

<!-- made by _build/build.py, edits here are lost -->
