# My SRS requirements, point by point

[Index](../00%20INDEX.md) · Start

The SRS gives me (23301371) four features: **2, 6, 10 and 12**. Each point below has its place in the code and the recipes that change it.

Backend paths start with `backend/`, frontend paths with `frontend/src/features/`, and worker paths with `agent/`.

## 2 · Training Job Queue Management

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **2.1** | takes many jobs into the queue of an active rental | `create_job` in `routers/jobs.py` calls `enqueue` in `job_queue.py` | [Limit the number of waiting jobs](../5%20F2%20Job%20Queue/F2%20Limit%20the%20number%20of%20waiting%20jobs.md), [Add a "High priority" checkbox that puts a job first](../5%20F2%20Job%20Queue/F2%20Add%20a%20High%20priority%20checkbox%20that%20puts%20a%20job%20first.md) |
| **2.2** | shows position, name, time and status | `get_queue` in `routers/jobs.py`; `QueuePanel` in `jobs/JobQueue.jsx` | [Show how many jobs wait and for how long](../5%20F2%20Job%20Queue/F2%20Show%20how%20many%20jobs%20wait%20and%20for%20how%20long.md) |
| **2.3** | reorders jobs that have not started | `order_queue`; `move` and the arrow buttons in `JobQueue.jsx` | [Reorder the queue with drag and drop](../5%20F2%20Job%20Queue/F2%20Reorder%20the%20queue%20with%20drag%20and%20drop.md), [Add a "To top" button to the queue](../5%20F2%20Job%20Queue/F2%20Add%20a%20To%20top%20button%20to%20the%20queue.md), [Sort the whole queue (by name, or reverse)](../5%20F2%20Job%20Queue/F2%20Sort%20the%20whole%20queue%20by%20name%20or%20reverse.md) |
| **2.4** | starts the next job when enough time remains | `next_job` in `routers/telemetry.py`; `min_remaining_minutes` in `rental_queues` | [Start the queue later (in 30 minutes, in 2 hours)](../5%20F2%20Job%20Queue/F2%20Start%20the%20queue%20later%20in%2030%20minutes%20in%202%20hours.md), [Change the default settings of a new queue](../5%20F2%20Job%20Queue/F2%20Change%20the%20default%20settings%20of%20a%20new%20queue.md) |
| **2.5** | pauses and resumes | `update_queue`; column `paused` | [Start the queue later (in 30 minutes, in 2 hours)](../5%20F2%20Job%20Queue/F2%20Start%20the%20queue%20later%20in%2030%20minutes%20in%202%20hours.md) |
| **2.6** | continues or pauses after a failed job | `pause_after_failure` in `job_queue.py` | [Pause the queue only after 2 failures in a row](../5%20F2%20Job%20Queue/F2%20Pause%20the%20queue%20only%20after%202%20failures%20in%20a%20row.md), [Change the default settings of a new queue](../5%20F2%20Job%20Queue/F2%20Change%20the%20default%20settings%20of%20a%20new%20queue.md) |
| **2.7** | removes one waiting job | `remove_pending` | [Remove all waiting jobs (Clear queue)](../5%20F2%20Job%20Queue/F2%20Remove%20all%20waiting%20jobs%20Clear%20queue.md) |
| **2.8** | starts nothing after the rental ends and tells the user | `close_waiting` in `job_queue.py`; notice `queue_ended` in the bell | [Notify both people when a rental is interrupted](../7%20F10%20Reliability%20and%20Recovery/F10%20Notify%20both%20people%20when%20a%20rental%20is%20interrupted.md) |

Questions and answers: [Viva: F2 Training Job Queue](../4%20Viva/Viva%20-%20F2%20Training%20Job%20Queue.md)

## 6 · Workspace Management and Google Drive Integration

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **6.1** | connects Google Drive and uses a folder as a workspace | `drive_auth_url`, `drive_connect`, `create_workspace` in `routers/drive_workspaces.py`; `drive.py`; `drive/FolderPicker.jsx` | [Rename a workspace](../6%20F6%20Google%20Drive%20Workspaces/F6%20Rename%20a%20workspace.md), [Add a description to a workspace (new column)](../6%20F6%20Google%20Drive%20Workspaces/F6%20Add%20a%20description%20to%20a%20workspace%20new%20column.md), [Limit the number of workspaces per user](../6%20F6%20Google%20Drive%20Workspaces/F6%20Limit%20the%20number%20of%20workspaces%20per%20user.md) |
| **6.2** | shows the files and marks script and config | `get_workspace`, `mark_files`; `Files` in `drive/Workspaces.jsx` | [Search the workspace files and show the total size](../6%20F6%20Google%20Drive%20Workspaces/F6%20Search%20the%20workspace%20files%20and%20show%20the%20total%20size.md), [Allow other file types as script or config file](../6%20F6%20Google%20Drive%20Workspaces/F6%20Allow%20other%20file%20types%20as%20script%20or%20config%20file.md), [Show the content of a file (preview)](../6%20F6%20Google%20Drive%20Workspaces/F6%20Show%20the%20content%20of%20a%20file%20preview.md) |
| **6.3** | copies the files to the job's folder on the host | `agent_files`, `agent_file`; `_stage` in `agent/agent.py`; the folder itself is F3 (Mehedi) | [Do not copy some folders to the host](../6%20F6%20Google%20Drive%20Workspaces/F6%20Do%20not%20copy%20some%20folders%20to%20the%20host.md) |
| **6.4** | saves checkpoints and outputs in Drive, to view and download | `_save_output`, `workspace_results`, `download_output`; `Results` in `Workspaces.jsx`; table `job_outputs` | [Show only checkpoints or only outputs](../6%20F6%20Google%20Drive%20Workspaces/F6%20Show%20only%20checkpoints%20or%20only%20outputs.md), [Download all results of a job as one ZIP](../6%20F6%20Google%20Drive%20Workspaces/F6%20Download%20all%20results%20of%20a%20job%20as%20one%20ZIP.md) |

Questions and answers: [Viva: F6 Google Drive Workspaces](../4%20Viva/Viva%20-%20F6%20Google%20Drive%20Workspaces.md)

## 10 · Reliability Monitoring and Session Recovery

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **10.1** | notices when a node misses several reports | `mark_offline` in `node_health.py`; `CONTACT_TIMEOUT` in `job_execution.py` | [Change when a node or a job counts as lost](../7%20F10%20Reliability%20and%20Recovery/F10%20Change%20when%20a%20node%20or%20a%20job%20counts%20as%20lost.md), [Notify both people when a rental is interrupted](../7%20F10%20Reliability%20and%20Recovery/F10%20Notify%20both%20people%20when%20a%20rental%20is%20interrupted.md) |
| **10.2** | interrupts the job, stops billing, refunds | `settle` in `billing.py` calls `interrupt_rental` in `job_execution.py` | [Notify both people when a rental is interrupted](../7%20F10%20Reliability%20and%20Recovery/F10%20Notify%20both%20people%20when%20a%20rental%20is%20interrupted.md), [Add a page with all interrupted jobs and their recovery](../7%20F10%20Reliability%20and%20Recovery/F10%20Add%20a%20page%20with%20all%20interrupted%20jobs%20and%20their%20recovery.md) |
| **10.3** | finds the latest checkpoint and offers another node | `_checkpoint`, `recovery`, `resume` in `routers/jobs.py`; `Recovery` in `jobs/JobDetail.jsx` | [Let the researcher choose an older checkpoint](../7%20F10%20Reliability%20and%20Recovery/F10%20Let%20the%20researcher%20choose%20an%20older%20checkpoint.md), [Limit how often a job can be resumed](../7%20F10%20Reliability%20and%20Recovery/F10%20Limit%20how%20often%20a%20job%20can%20be%20resumed.md) |
| **10.4** | records the result and cleans the disconnected host | table `job_recoveries`; `agent/recovery.py` keeps one checkpoint until it is uploaded, then deletes it | [Add a page with all interrupted jobs and their recovery](../7%20F10%20Reliability%20and%20Recovery/F10%20Add%20a%20page%20with%20all%20interrupted%20jobs%20and%20their%20recovery.md) |
| **10.5** | calculates the host's reliability score | `sessions_count`, `interrupted_count` in `nodes`; `_host_reputation` in `routers/nodes.py`; `Reputation` in `marketplace/Marketplace.jsx` | [Filter the marketplace by host reliability](../7%20F10%20Reliability%20and%20Recovery/F10%20Filter%20the%20marketplace%20by%20host%20reliability.md), [Show a reliability level (Excellent, Good, Low)](../7%20F10%20Reliability%20and%20Recovery/F10%20Show%20a%20reliability%20level%20Excellent%20Good%20Low.md), [Show a score only after 5 sessions](../7%20F10%20Reliability%20and%20Recovery/F10%20Show%20a%20score%20only%20after%205%20sessions.md), [Show completed and interrupted sessions per node](../7%20F10%20Reliability%20and%20Recovery/F10%20Show%20completed%20and%20interrupted%20sessions%20per%20node.md) |

Questions and answers: [Viva: F10 Reliability and Recovery](../4%20Viva/Viva%20-%20F10%20Reliability%20and%20Recovery.md)

## 12 · Compute Node Hardware Verification and Resource Validation

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **12.1** | gives the worker as a ZIP with instructions | `worker_agent` in `routers/nodes.py`; `marketplace/WorkerSetup.jsx`; `agent/CONNECT.md` | [Add a start file to the worker ZIP](../8%20F12%20Hardware%20Verification/F12%20Add%20a%20start%20file%20to%20the%20worker%20ZIP.md), [Add a "New key" button (replace the worker key)](../8%20F12%20Hardware%20Verification/F12%20Add%20a%20New%20key%20button%20replace%20the%20worker%20key.md) |
| **12.2** | detects GPU, VRAM, CPU, cores, RAM, disk, Python | `inventory`, `disk` in `agent/hardware.py`; GPU in `agent/metrics.py` | [Verify a new specification (operating system)](../8%20F12%20Hardware%20Verification/F12%20Verify%20a%20new%20specification%20operating%20system.md) |
| **12.3** | compares detected and registered values | `verify_report`, `_matches`, `_model` in `verification.py` | [Change what counts as "Verified"](../8%20F12%20Hardware%20Verification/F12%20Change%20what%20counts%20as%20Verified.md), [Verify a new specification (operating system)](../8%20F12%20Hardware%20Verification/F12%20Verify%20a%20new%20specification%20operating%20system.md), [Refuse nodes that are too small](../8%20F12%20Hardware%20Verification/F12%20Refuse%20nodes%20that%20are%20too%20small.md) |
| **12.4** | sets pending, verified or mismatch, never from simulated values | `verify_report`, `_record` | [Count verified and mismatched nodes on My Nodes](../8%20F12%20Hardware%20Verification/F12%20Count%20verified%20and%20mismatched%20nodes%20on%20My%20Nodes.md) |
| **12.5** | shows both side by side, allows correction and a new check | `Comparison` in `marketplace/HardwareVerification.jsx`; `reverify` | [Show how large the difference is](../8%20F12%20Hardware%20Verification/F12%20Show%20how%20large%20the%20difference%20is.md), [Check all my nodes with one button](../8%20F12%20Hardware%20Verification/F12%20Check%20all%20my%20nodes%20with%20one%20button.md), [Limit how often Re-verify can be pressed](../8%20F12%20Hardware%20Verification/F12%20Limit%20how%20often%20Re-verify%20can%20be%20pressed.md) |
| **12.6** | blocks rentals of nodes that are not verified, shows a badge | `require_available` in `billing.py`; `VerificationBadge` in `core/ui.jsx` | [Add an on/off filter (verified GPUs only), frontend only](../8%20F12%20Hardware%20Verification/F12%20Add%20an%20on%20or%20off%20filter%20verified%20GPUs%20only%20frontend%20only.md) |
| **12.7** | checks again after changes | `request_check` in `update_node`; each report runs `verify_report` | [Check all my nodes with one button](../8%20F12%20Hardware%20Verification/F12%20Check%20all%20my%20nodes%20with%20one%20button.md) |
| **12.8** | keeps a history | table `node_verifications`; `verification` in `routers/nodes.py` | [Filter the verification history by result](../8%20F12%20Hardware%20Verification/F12%20Filter%20the%20verification%20history%20by%20result.md) |

Questions and answers: [Viva: F12 Hardware Verification](../4%20Viva/Viva%20-%20F12%20Hardware%20Verification.md)

## The other features

| SRS | Feature | Member |
|---|---|---|
| 1, 4, 8, 9 | Marketplace, AI estimate, job submission, training studio | Shakibul (23301399) |
| 3, 5, 7, 11 | Workspace isolation, worker and telemetry, wallet and billing, rentals | Mehedi (23301352) |

---

Search words: srs requirement functional point number where is it in the code 23301371 feature 2 6 10 12 proof traceability

<!-- made by _build/build.py, edits here are lost -->
