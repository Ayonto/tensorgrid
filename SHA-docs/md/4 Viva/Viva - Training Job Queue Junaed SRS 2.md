# Viva: Training Job Queue (Junaed, SRS 2)

[Index](../00%20INDEX.md) · Viva

The SRS gives this feature to Junaed. My job submission (8.4) puts each accepted job into it.

**What is the queue for?**
One rental runs one job at a time. The others wait and start automatically, so paid time is not wasted between jobs.

**What is the order?**
First in, first out, until the user changes it. Each waiting job has a `sort_rank`. The lowest number goes first.

**What can the user change?**
Move jobs up and down, remove a job, pause the queue, pause after a failure, and set the minimum time that must be left.

**What does "minimum remaining time" do?**
It does not start a new job if the rental ends too soon.

**What if a job starts while I reorder?**
The browser sends the order it saw (`expected_order`). If it is no longer correct, the server answers 409 and the page loads the new order. This is optimistic concurrency control.

**Why `sort_rank` and not the time?**
Some databases store times only in seconds, so two jobs could have the same time. Reordering would also need false times.

**What happens to waiting jobs when the rental ends?**
They become `interrupted`, and the researcher gets one notice.

**Why are the queue settings in another table?**
Most rentals use the defaults. A row is created only when something is changed.

---

Search words: viva queue fifo order pause priority question explain

<!-- made by _build/build.py, edits here are lost -->
