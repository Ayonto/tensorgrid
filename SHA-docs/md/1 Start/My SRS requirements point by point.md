# My SRS requirements, point by point

[Index](../00%20INDEX.md) · Start

The SRS gives me (23301399) four features: **1, 4, 8 and 9**. Each point below has its place in the code and the recipes that change it.

Backend paths start with `backend/`, frontend paths with `frontend/src/features/`.

## 1 · GPU Marketplace and Compute Node Management

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **1.1** | lets a host register and update a node | `register_node`, `update_node` in `routers/nodes.py`; form `marketplace/NodeForm.jsx`; table `nodes` | [Add a new field to a GPU (Location), new column](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md), [Add a new field to a GPU without changing the old table](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20new%20field%20to%20a%20GPU%20without%20changing%20the%20old%20table.md), [Change the price of all my nodes by a percentage](../5%20F1%20Marketplace%20and%20Nodes/F1%20Change%20the%20price%20of%20all%20my%20nodes%20by%20a%20percentage.md) |
| **1.2** | checks the details; only the owner edits or removes | rules: `NodeCreate`, `NodeUpdate` in `schemas.py` and `validate` in `NodeForm.jsx`; owner: `node.host_id != host.id` gives 403 in `update_node`, `delete_node` | [Change a validation limit (minimum hourly rate ৳10)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Change%20a%20validation%20limit%20minimum%20hourly%20rate%20%E0%A7%B310.md), [Add a rule between two fields (RAM must be at least VRAM)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20rule%20between%20two%20fields%20RAM%20must%20be%20at%20least%20VRAM.md), [Limit how many nodes a host can register](../5%20F1%20Marketplace%20and%20Nodes/F1%20Limit%20how%20many%20nodes%20a%20host%20can%20register.md) |
| **1.3** | gives each node an API key and a status | `agent_api_key` in `register_node`, shown by `AgentKey` in `marketplace/MyNodes.jsx`; column `nodes.status` (available is stored as `online`), changed by the worker's reports | [Add a "New key" button (replace the worker key)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20New%20key%20button%20replace%20the%20worker%20key.md), [Add a quick Pause / Resume button to My Nodes](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20quick%20Pause%20or%20Resume%20button%20to%20My%20Nodes.md) |
| **1.4** | shows nodes, price, host reputation and a detail page | `list_nodes`, `get_node`, `_host_reputation`; `marketplace/Marketplace.jsx` (`GpuCard`, `Reputation`), `marketplace/NodeDetail.jsx` | [Show more information on the GPU card](../5%20F1%20Marketplace%20and%20Nodes/F1%20Show%20more%20information%20on%20the%20GPU%20card.md), [Compare GPUs side by side](../5%20F1%20Marketplace%20and%20Nodes/F1%20Compare%20GPUs%20side%20by%20side.md), [Add ratings and reviews for a GPU](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20ratings%20and%20reviews%20for%20a%20GPU.md), [Show similar GPUs on the GPU page](../5%20F1%20Marketplace%20and%20Nodes/F1%20Show%20similar%20GPUs%20on%20the%20GPU%20page.md) |
| **1.5** | filters by VRAM and price, sorts by price or VRAM | `min_vram`, `max_price`, `SORTS` in `list_nodes`; the filter panel in `Marketplace.jsx` | [Add a number filter (minimum system RAM)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20number%20filter%20minimum%20system%20RAM.md), [Add a minimum price (price range)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20minimum%20price%20price%20range.md), [Add new sort options (RAM, newest, most reliable)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20new%20sort%20options%20RAM%20newest%20most%20reliable.md) |

Questions and answers: [Viva: F1 Marketplace and Nodes](../4%20Viva/Viva%20-%20F1%20Marketplace%20and%20Nodes.md)

## 4 · AI Based Resource Estimation

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **4.1** | takes model details and batch size, and checks them | `EstimateRequest` in `schemas.py`; `check` in `marketplace/EstimateResources.jsx` | [Add a new input to the estimator (dataset size)](../6%20F4%20AI%20Estimation/F4%20Add%20a%20new%20input%20to%20the%20estimator%20dataset%20size.md), [Add a new preset (example model) button](../6%20F4%20AI%20Estimation/F4%20Add%20a%20new%20preset%20example%20model%20button.md) |
| **4.2** | estimates VRAM and RAM with Gemini, as advice only | `ask_gemini`, `parse_estimate` in `routers/estimate.py`; the "Advisory estimate" badge in `Result` | [Recommend 20% extra VRAM for safety](../6%20F4%20AI%20Estimation/F4%20Recommend%2020%25%20extra%20VRAM%20for%20safety.md), [Show how many GPUs fit, and the cheapest one](../6%20F4%20AI%20Estimation/F4%20Show%20how%20many%20GPUs%20fit%20and%20the%20cheapest%20one.md), [Save every estimate and show the history](../6%20F4%20AI%20Estimation/F4%20Save%20every%20estimate%20and%20show%20the%20history.md) |
| **4.3** | says clearly when there is no estimate, and shows no numbers | `EstimateUnavailable` in `routers/estimate.py`: 429 quota used up, 503 not reachable, 502 unusable answer | [Limit how many estimates a user can run](../6%20F4%20AI%20Estimation/F4%20Limit%20how%20many%20estimates%20a%20user%20can%20run.md) |

Questions and answers: [Viva: F4 AI Resource Estimation](../4%20Viva/Viva%20-%20F4%20AI%20Resource%20Estimation.md)

## 8 · Job Submission and Training Execution

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **8.1** | lets me choose one of my active rentals | `GET /jobs/rentals` (`job_rentals`) in `routers/jobs.py`; the rental list in `jobs/NewJob.jsx` | [Add a field to the New job form (Description), new column](../7%20F8%20Job%20Submission/F8%20Add%20a%20field%20to%20the%20New%20job%20form%20Description%20new%20column.md) |
| **8.2** | takes the run specification | `JobCreate` in `schemas.py`; `RunForm` in `NewJob.jsx`; table `jobs` | [Add a field to the New job form (Description), new column](../7%20F8%20Job%20Submission/F8%20Add%20a%20field%20to%20the%20New%20job%20form%20Description%20new%20column.md), [Copy any form control (dropdown, radio, checkbox, date, slider, file)](../9%20Any%20feature/Copy%20any%20form%20control%20dropdown%20radio%20checkbox%20date%20slider%20file.md) |
| **8.3** | checks it, and that the rental has time left | `_validate` in `routers/jobs.py`; `validate_spec`, `time_left` in `job_execution.py` | [Do not allow two open jobs with the same name](../7%20F8%20Job%20Submission/F8%20Do%20not%20allow%20two%20open%20jobs%20with%20the%20same%20name.md), [Limit the number of waiting jobs](../10%20Job%20Queue%20%28Junaed%2C%20SRS%202%29/Queue%20Limit%20the%20number%20of%20waiting%20jobs.md) |
| **8.4** | queues the job, gives it to the worker, tracks the status | `create_job` and `launch_job`; the worker asks `next_job` in `routers/telemetry.py`; `finish` in `job_execution.py` | [Show job counts (running, completed, failed)](../7%20F8%20Job%20Submission/F8%20Show%20job%20counts%20running%20completed%20failed.md), [Sort jobs and filter them by date](../7%20F8%20Job%20Submission/F8%20Sort%20jobs%20and%20filter%20them%20by%20date.md), [Change a status text or colour, or add a new status](../9%20Any%20feature/Change%20a%20status%20text%20or%20colour%20or%20add%20a%20new%20status.md) |
| **8.5** | prepares Python, installs dependencies, runs, saves logs and files | the worker program: `prepare` and `supervise` in `agent/execution.py`, `_execute` and `upload_results` in `agent/agent.py` | none, explain it with [How the whole system works](../2%20Map/How%20the%20whole%20system%20works.md) |
| **8.6** | stops a job on request or when the rental ends, and saves files first | `stop_job`; `control` in `routers/telemetry.py` tells the worker to stop; `_execute` uploads the files before it reports the end | [Stop a job automatically after N minutes](../7%20F8%20Job%20Submission/F8%20Stop%20a%20job%20automatically%20after%20N%20minutes.md) |

Questions and answers: [Viva: F8 Job Submission](../4%20Viva/Viva%20-%20F8%20Job%20Submission.md)

## 9 · Active Training Studio and Results Management

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **9.1** | shows live output and errors, status, time left and cost | `jobs/Terminal.jsx`, `job_logs`; `RentalSummary` in `jobs/StudioPanels.jsx`; `snapshot` and `_billing` in `training_studio.py` | [Show only errors or only output in the terminal](../8%20F9%20Training%20Studio/F9%20Show%20only%20errors%20or%20only%20output%20in%20the%20terminal.md), [Highlight errors and count them](../8%20F9%20Training%20Studio/F9%20Highlight%20errors%20and%20count%20them.md), [Show a training progress bar and time left](../8%20F9%20Training%20Studio/F9%20Show%20a%20training%20progress%20bar%20and%20time%20left.md), [Warn when the rental is almost over](../8%20F9%20Training%20Studio/F9%20Warn%20when%20the%20rental%20is%20almost%20over.md) |
| **9.2** | shows GPU, VRAM, CPU, RAM and temperature, and labels simulated values | `Telemetry` in `StudioPanels.jsx` (badge "Simulated"); `snapshot` reads `node_telemetry` | [Draw GPU temperature and usage over time](../8%20F9%20Training%20Studio/F9%20Draw%20GPU%20temperature%20and%20usage%20over%20time.md), [Warn when the GPU is too hot](../8%20F9%20Training%20Studio/F9%20Warn%20when%20the%20GPU%20is%20too%20hot.md) |
| **9.3** | shows metrics only when the script prints them | `measurements` in `jobs/transcript.js`; no match means no metrics | [Draw the training-loss curve automatically](../8%20F9%20Training%20Studio/F9%20Draw%20the%20training-loss%20curve%20automatically.md) |
| **9.4** | lets me stop the job or extend the rental here | `act` in `jobs/JobDetail.jsx`; it calls `POST /jobs/{id}/stop` or `POST /rentals/{id}/extend` | [Warn when the rental is almost over](../8%20F9%20Training%20Studio/F9%20Warn%20when%20the%20rental%20is%20almost%20over.md), [Stop a job automatically after N minutes](../7%20F8%20Job%20Submission/F8%20Stop%20a%20job%20automatically%20after%20N%20minutes.md) |
| **9.5** | lists output files and checkpoints and saves them to Drive | `Results` in `StudioPanels.jsx`; table `job_outputs`; the worker uploads the files | [Show the total size and search the saved files](../8%20F9%20Training%20Studio/F9%20Show%20the%20total%20size%20and%20search%20the%20saved%20files.md) |
| **9.6** | keeps a history that I can open again | `jobs/MyJobs.jsx`, `list_jobs`; a finished job opens the same page `/jobs/1` with its logs and files | [Sort jobs and filter them by date](../7%20F8%20Job%20Submission/F8%20Sort%20jobs%20and%20filter%20them%20by%20date.md), [Export a table to CSV (Excel)](../7%20F8%20Job%20Submission/F8%20Export%20a%20table%20to%20CSV%20Excel.md), [Copy a finished job into a new draft (Run again)](../7%20F8%20Job%20Submission/F8%20Copy%20a%20finished%20job%20into%20a%20new%20draft%20Run%20again.md) |

Questions and answers: [Viva: F9 Training Studio](../4%20Viva/Viva%20-%20F9%20Training%20Studio.md)

## The other features

| SRS | Feature | Member |
|---|---|---|
| 2 | Training Job Queue | Junaed (23301371) |
| 3 | Workspace isolation | Mehedi (23301352) |
| 5 | Worker agent and telemetry | Mehedi |
| 6 | Workspaces and Google Drive | Junaed |
| 7 | Wallet, escrow and billing | Mehedi |
| 10 | Reliability and recovery | Junaed |
| 11 | Rentals and fixed pricing | Mehedi |
| 12 | Hardware verification | Junaed |

This guide still has recipes and answers for 2 and 12, in case they come up.

---

Search words: srs requirement functional point number where is it in the code 23301399 feature 1 4 8 9 proof traceability

<!-- made by _build/build.py, edits here are lost -->
