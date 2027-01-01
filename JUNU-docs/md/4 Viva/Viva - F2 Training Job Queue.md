# Viva: F2 Training Job Queue

[Index](../00%20INDEX.md) · Viva

**What is the queue for?**
One rental runs one job at a time. The others wait and start automatically, so paid time is not wasted between jobs.

**What is the order?**
First in, first out, until the user changes it. Each waiting job has a `sort_rank`. The lowest number goes first.

**What can the user change?**
Move jobs up and down, remove a job, pause the queue, pause after a failure, and set the minimum time that must be left.

**Who starts the next job?**
The worker on the host's PC asks `GET /agent/jobs/next`. `next_job` checks: rental active, no job running, queue not paused, enough time left. Then it gives the first waiting job.

**What does "minimum time to start a job" do?**
It does not start a new job if the rental ends too soon. Without this, a job could start and be cut off.

**Can two jobs start at the same moment?**
No. The node, the rental and the queue rows are locked, and `job_runs.active_node_id` is unique, so the database refuses a second running job on one node.

**What if a job starts while I reorder?**
The browser sends the order it saw (`expected_order`). If it is no longer correct, the server answers 409 and the page loads the new order. This is optimistic concurrency control.

**Why `sort_rank` and not the time?**
Some databases store times only in seconds, so two jobs could have the same time. Reordering would also need false times.

**What happens to waiting jobs when the rental ends?**
`close_waiting` sets them to `interrupted`, and the researcher gets one notice in the bell with the number of jobs.

**Does a pause stop the running job?**
No. It only stops the automatic start of the next one. Billing continues, and the page says so.

**Why are the settings in another table?**
Most rentals use the defaults. A row is created only when something is changed.

---

Search words: viva f2 queue fifo order pause resume priority sort_rank question explain

<!-- made by _build/build.py, edits here are lost -->
