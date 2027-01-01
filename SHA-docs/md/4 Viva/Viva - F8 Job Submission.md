# Viva: F8 Job Submission

[Index](../00%20INDEX.md) · Viva

**What is checked before a job is accepted?**
`_validate` checks: the rental is mine and has time left, the workspace is mine, Drive is connected, the script and the dependency file exist, the Python version is offered by the node, and the worker is online with a live report. Drafts skip only the last check.

**What is the difference between a draft and a queued job?**
A draft is only saved. `launch` checks everything again and puts it in the queue.

**Why check again at launch?**
Time has passed. The rental may have ended or the file may be gone.

**Why is the command split with `shlex`?**
It splits like a terminal and understands quotes. The worker can then start Python with a list of arguments and without a shell, so text such as `; del` is not run as a command.

**How do you stop a user from leaving the project folder?**
`relative_path` refuses `..`, drive letters, reserved Windows names and special characters. On the host's PC the worker also runs the job inside a guard (F3).

**Why can the output and checkpoint folders not be inside each other?**
The same file would be uploaded twice and have two meanings.

**How does a job start?**
The worker asks for it. The server gives a job only if the node is rented, has no running job, the queue is not paused and time is left.

**How do you make sure that a job does not run twice?**
The status changes with a conditional update (only if it is still `queued`), and `job_runs.active_node_id` is unique, so a node can own only one job.

**How does Stop work?**
The server sets `stop_requested`. The worker reads it in its next control call, ends the process and uploads the results.

**And if the worker disappears?**
After 45 seconds without contact the server marks the job `interrupted`.

**Who pays for a job?**
Nobody pays for a job directly. The rental is billed (F7). One rental can run many jobs.

---

Search words: viva f8 job submission validation status launch stop question explain

<!-- made by _build/build.py, edits here are lost -->
