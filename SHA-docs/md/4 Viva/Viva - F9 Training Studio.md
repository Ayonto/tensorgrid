# Viva: F9 Training Studio

[Index](../00%20INDEX.md) · Viva

**What does the studio show?**
Status, runtime, remaining rental time, cost, GPU telemetry, the live terminal, the latest metrics and the saved files, on one page.

**How is it live without WebSockets?**
Polling. The studio asks every 2 seconds, the terminal every 1.5 seconds. It stops when the job ends.

**Why not WebSockets?**
Polling is simple, works through the Vercel proxy and repairs itself after a lost connection. The price is more requests and up to 2 seconds of delay.

**Does the terminal load the whole log every time?**
No. Each log piece has a number. The page asks `logs?after=120` and receives only newer pieces, at most 100 at a time.

**What if the worker sends the same log piece twice?**
Job id and sequence number are the primary key, so a repeat is recognised and not stored twice (idempotent).

**How do you find the loss?**
`transcript.js` uses a regular expression for known names such as `loss`, `val_loss` and `accuracy` followed by a number. It reads only the training output, not the pip installation.

**Is there a loss chart?**
In the submitted version the page shows the latest values only. [Draw the training-loss curve automatically](../9%20F9%20Training%20Studio/F9%20Draw%20the%20training-loss%20curve%20automatically.md) adds the curve.

**Is the cost final?**
While the rental runs it is an estimate: full minutes up to the last valid report × the locked rate. At the end the billing feature (F7) gives the final amount.

**Why is old telemetry hidden?**
A node can have another renter before or after. The query returns only reports made during this job.

---

Search words: viva f9 studio terminal logs live polling telemetry metrics question explain

<!-- made by _build/build.py, edits here are lost -->
