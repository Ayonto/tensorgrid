# Viva: F10 Reliability and Recovery

[Index](../00%20INDEX.md) · Viva

**How do you notice a disconnected host?**
The worker reports every 10 seconds. After 3 missed reports (30 seconds), `mark_offline` sets the node offline. A background thread checks this every 10 seconds.

**What if the PC still reports but the training process is dead?**
A running job has its own contact time in `job_runs`. After 45 seconds without contact it is interrupted too (`expire_jobs`).

**What happens then?**
In one transaction: the rental and the job become `interrupted`, the bill ends at the last valid report, the rest of the escrow returns, and the node gets one more interrupted session.

**How does recovery work?**
The page looks for the newest checkpoint in Drive. The server checks that the file still exists, is not in the trash and has the right size. The researcher chooses another rented node, and `resume` creates a new job.

**How does the script continue from the checkpoint?**
The worker copies the file into the new job and sets the variable `TG_RESUME_CHECKPOINT`. The script must load it. If it does not, training starts from the beginning. The page says this clearly.

**Why a new job and not the old one?**
The old job keeps its real history and bill. `job_recoveries` connects both. The status of the new job is the result of the recovery.

**Can I resume twice?**
Not the same job. `source_id` is the primary key, so a second try gets 409, also with two clicks at the same moment.

**Why must it be another node?**
SRS 10.3 says so, and the old node has just failed.

**What is saved when the host comes back?**
The worker keeps only the newest checkpoint that was not uploaded, deletes the other job files, uploads the checkpoint, and then deletes it too (`agent/recovery.py`).

**How is reliability calculated?**
`100 × (sessions − interrupted) / sessions` over all nodes of one host (`_host_reputation`). Without sessions the page shows "New host".

**Is that fair to the host?**
Each interruption counts the same, also a short power cut. [Show a score only after 5 sessions](../7%20F10%20Reliability%20and%20Recovery/F10%20Show%20a%20score%20only%20after%205%20sessions.md) shows a first improvement.

---

Search words: viva f10 recovery checkpoint resume interrupted reliability score missed reports refund question explain

<!-- made by _build/build.py, edits here are lost -->
