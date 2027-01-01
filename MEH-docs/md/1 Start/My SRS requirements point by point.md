# My SRS requirements, point by point

[Index](../00%20INDEX.md) · Start

The SRS gives me (23301352) four features: **3, 5, 7 and 11**. Each point below has its place in the code and the recipes that change it.

Backend paths start with `backend/`, frontend paths with `frontend/src/features/`, and worker paths with `agent/`.

## 3 · Secure Workspace Isolation and Host File-System Protection

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **3.1** | gives each job one folder, the only place it may read and write | `JobWorkspace` in `agent/sandbox.py`: `<training folder>/…/job-<id>` | [Stop a job that fills the disk (workspace size limit)](../5%20F3%20Workspace%20Isolation/F3%20Stop%20a%20job%20that%20fills%20the%20disk%20workspace%20size%20limit.md) |
| **3.2** | checks every path: "..", absolute paths, links that lead outside | `textual_reason`, `is_inside`, `resolve` in `agent/sandbox.py` | [Search and filter the blocked accesses](../5%20F3%20Workspace%20Isolation/F3%20Search%20and%20filter%20the%20blocked%20accesses.md), [Count the attempts by reason (GROUP BY) and draw bars](../5%20F3%20Workspace%20Isolation/F3%20Count%20the%20attempts%20by%20reason%20GROUP%20BY%20and%20draw%20bars.md) |
| **3.3** | creates the folder first and keeps the job inside it | `create`, `write_file`, `run_python`; the job runs under `agent/guard_boot.py` | [Stop a job that fills the disk (workspace size limit)](../5%20F3%20Workspace%20Isolation/F3%20Stop%20a%20job%20that%20fills%20the%20disk%20workspace%20size%20limit.md) |
| **3.4** | deletes the folder when the job ends, stops or crashes | `cleanup` in `__exit__`, `_remove_tree`; `cleanup_stale` after a crash | none, show it with `demo_sandbox.py` ([Viva: F3 Workspace Isolation](../4%20Viva/Viva%20-%20F3%20Workspace%20Isolation.md)) |
| **3.5** | records each blocked attempt and stops the job after repeated ones | `report_violation`, `MAX_VIOLATIONS` in `routers/workspace.py`; table `workspace_violations`; page `workspace/WorkspaceSecurity.jsx` | [Change how many blocked attempts stop a job](../5%20F3%20Workspace%20Isolation/F3%20Change%20how%20many%20blocked%20attempts%20stop%20a%20job.md), [Show a severity (High, Medium) for each attempt](../5%20F3%20Workspace%20Isolation/F3%20Show%20a%20severity%20High%20Medium%20for%20each%20attempt.md), [Let the host mark an attempt as reviewed (new table)](../5%20F3%20Workspace%20Isolation/F3%20Let%20the%20host%20mark%20an%20attempt%20as%20reviewed%20new%20table.md), [Refuse renters whose jobs were stopped too often](../5%20F3%20Workspace%20Isolation/F3%20Refuse%20renters%20whose%20jobs%20were%20stopped%20too%20often.md), [Show only the last 24 hours or 7 days](../5%20F3%20Workspace%20Isolation/F3%20Show%20only%20the%20last%2024%20hours%20or%207%20days.md) |

Questions and answers: [Viva: F3 Workspace Isolation](../4%20Viva/Viva%20-%20F3%20Workspace%20Isolation.md)

## 5 · Host Worker Agent and Hardware Telemetry

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **5.1** | has a worker that connects with the node's API key | `Platform` in `agent/agent.py`; `get_agent_node` in `deps.py` reads the header `X-Agent-Key` | none, explain it with [How the whole system works](../2%20Map/How%20the%20whole%20system%20works.md) |
| **5.2** | reports GPU, VRAM, CPU, RAM and temperature; labels simulated values | `heartbeats` in `agent/agent.py`, `Sampler`, `read_nvidia`, `SimulatedGpu` in `agent/metrics.py`; `heartbeat` in `routers/telemetry.py` | [Report a new value from the GPU (power in watts)](../6%20F5%20Worker%20and%20Telemetry/F5%20Report%20a%20new%20value%20from%20the%20GPU%20power%20in%20watts.md), [Change how often nodes report and when they count as offline](../6%20F5%20Worker%20and%20Telemetry/F5%20Change%20how%20often%20nodes%20report%20and%20when%20they%20count%20as%20offline.md) |
| **5.3** | sets online, offline, busy or throttled | `state_from_report`, `mark_offline` in `node_health.py` | [Change how often nodes report and when they count as offline](../6%20F5%20Worker%20and%20Telemetry/F5%20Change%20how%20often%20nodes%20report%20and%20when%20they%20count%20as%20offline.md), [Record every status change (new table)](../6%20F5%20Worker%20and%20Telemetry/F5%20Record%20every%20status%20change%20new%20table.md), [Change the temperature limit on the Telemetry page](../6%20F5%20Worker%20and%20Telemetry/F5%20Change%20the%20temperature%20limit%20on%20the%20Telemetry%20page.md) |
| **5.4** | shows current values, history and state to the host | `telemetry/Telemetry.jsx`, `telemetry/LineChart.jsx`; `GET /telemetry/nodes` | [Add another chart (VRAM) to Telemetry](../6%20F5%20Worker%20and%20Telemetry/F5%20Add%20another%20chart%20VRAM%20to%20Telemetry.md), [Add a time range and keep the history longer](../6%20F5%20Worker%20and%20Telemetry/F5%20Add%20a%20time%20range%20and%20keep%20the%20history%20longer.md), [Show average and highest values for the period](../6%20F5%20Worker%20and%20Telemetry/F5%20Show%20average%20and%20highest%20values%20for%20the%20period.md), [Show the uptime of the last 24 hours](../6%20F5%20Worker%20and%20Telemetry/F5%20Show%20the%20uptime%20of%20the%20last%2024%20hours.md), [Download the telemetry history as CSV](../6%20F5%20Worker%20and%20Telemetry/F5%20Download%20the%20telemetry%20history%20as%20CSV.md), [Warn the host before the temperature limit](../6%20F5%20Worker%20and%20Telemetry/F5%20Warn%20the%20host%20before%20the%20temperature%20limit.md) |
| **5.5** | creates and removes the job folder and enforces feature 3 | `run_job`, `_execute` in `agent/agent.py` use `JobWorkspace` | [Stop a job that fills the disk (workspace size limit)](../5%20F3%20Workspace%20Isolation/F3%20Stop%20a%20job%20that%20fills%20the%20disk%20workspace%20size%20limit.md) |

Questions and answers: [Viva: F5 Worker Agent and Telemetry](../4%20Viva/Viva%20-%20F5%20Worker%20Agent%20and%20Telemetry.md)

## 7 · Wallet, Escrow, and Compute Billing

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **7.1** | has one BDT wallet with history for both modes | `get_wallet`, `transactions` in `routers/wallet.py`; `wallet/index.jsx`, `wallet/Activity.jsx`; tables `wallets`, `transactions` | [Filter transactions by date](../7%20F7%20Wallet%20and%20Billing/F7%20Filter%20transactions%20by%20date.md), [Show money in and out per month (GROUP BY and chart)](../7%20F7%20Wallet%20and%20Billing/F7%20Show%20money%20in%20and%20out%20per%20month%20GROUP%20BY%20and%20chart.md), [Send credit to another user](../7%20F7%20Wallet%20and%20Billing/F7%20Send%20credit%20to%20another%20user.md), [Warn when the balance is low](../7%20F7%20Wallet%20and%20Billing/F7%20Warn%20when%20the%20balance%20is%20low.md) |
| **7.2** | adds credit with a sandbox payment and verifies it first | `checkout`, `_verify`, `reconcile` in `shurjopay.py`; `wallet/AddFunds.jsx` | [Change the top-up limits and the quick amounts](../7%20F7%20Wallet%20and%20Billing/F7%20Change%20the%20top-up%20limits%20and%20the%20quick%20amounts.md), [Redeem a voucher code for credit (new table)](../7%20F7%20Wallet%20and%20Billing/F7%20Redeem%20a%20voucher%20code%20for%20credit%20new%20table.md) |
| **7.3** | holds the full cost before the rental starts, or refuses | `reserve_escrow` in `billing.py`, called by `rent_gpu` | [Set a monthly spending limit (new table)](../7%20F7%20Wallet%20and%20Billing/F7%20Set%20a%20monthly%20spending%20limit%20new%20table.md) |
| **7.4** | charges per minute for real time, pays the host, returns the rest | `compute_cost`, `settle` in `billing.py` | [Charge at least 10 minutes](../7%20F7%20Wallet%20and%20Billing/F7%20Charge%20at%20least%2010%20minutes.md), [Take a platform fee from the host's earnings](../7%20F7%20Wallet%20and%20Billing/F7%20Take%20a%20platform%20fee%20from%20the%20host%27s%20earnings.md), [Show and print a receipt for a rental](../7%20F7%20Wallet%20and%20Billing/F7%20Show%20and%20print%20a%20receipt%20for%20a%20rental.md), [Set a minimum for withdrawals](../7%20F7%20Wallet%20and%20Billing/F7%20Set%20a%20minimum%20for%20withdrawals.md) |
| **7.5** | extends a rental at the same rate and warns near the end | `extend_rental` in `routers/rentals.py`; `wallet/Escrow.jsx` | [Change when the "ending soon" warning appears](../8%20F11%20Rentals%20and%20Pricing/F11%20Change%20when%20the%20ending%20soon%20warning%20appears.md) |
| **7.6** | stops billing at the last valid report when a rental ends early | `last_valid`, `settle`, `settle_if_due` in `billing.py` | [Charge at least 10 minutes](../7%20F7%20Wallet%20and%20Billing/F7%20Charge%20at%20least%2010%20minutes.md), [Let the host end an active session](../8%20F11%20Rentals%20and%20Pricing/F11%20Let%20the%20host%20end%20an%20active%20session.md) |
| **7.7** | records refunds and prevents double payments | `refund_charge`, `claim_request` in `billing.py`; table `billing_requests`; the unique `gateway_id` of a payment | [Send credit to another user](../7%20F7%20Wallet%20and%20Billing/F7%20Send%20credit%20to%20another%20user.md), [Redeem a voucher code for credit (new table)](../7%20F7%20Wallet%20and%20Billing/F7%20Redeem%20a%20voucher%20code%20for%20credit%20new%20table.md) |

The SRS says **SSLCommerz** in 7.2. The code uses the **shurjoPay Sandbox**. Be ready to explain that: [Viva: F7 Wallet, Escrow and Billing](../4%20Viva/Viva%20-%20F7%20Wallet%20Escrow%20and%20Billing.md).

## 11 · Node Rental and Fixed Hourly Pricing

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **11.1** | lets the host set the price and automatic or manual approval | `update_pricing` in `routers/rentals.py`; `PriceEditor` in `rentals/HostRentals.jsx`; table `node_booking_policies` | [Save and show the price history of a node](../8%20F11%20Rentals%20and%20Pricing/F11%20Save%20and%20show%20the%20price%20history%20of%20a%20node.md) |
| **11.2** | lets a researcher rent for whole hours and shows the cost first | `RentalCreate` in `schemas.py`, `rent_gpu`; `rentals/Booking.jsx` | [Limit how long a rental can be](../8%20F11%20Rentals%20and%20Pricing/F11%20Limit%20how%20long%20a%20rental%20can%20be.md), [Give a discount for long rentals](../8%20F11%20Rentals%20and%20Pricing/F11%20Give%20a%20discount%20for%20long%20rentals.md), [Let the researcher write a message to the host](../8%20F11%20Rentals%20and%20Pricing/F11%20Let%20the%20researcher%20write%20a%20message%20to%20the%20host.md), [Limit how many GPUs one researcher can rent at once](../8%20F11%20Rentals%20and%20Pricing/F11%20Limit%20how%20many%20GPUs%20one%20researcher%20can%20rent%20at%20once.md), [Add a "Rent again" button](../8%20F11%20Rentals%20and%20Pricing/F11%20Add%20a%20Rent%20again%20button.md) |
| **11.3** | holds the money and confirms to both people | `reserve_escrow`, `_activate`, `_notify`; the bell `rentals/RentalUpdates.jsx`; table `rental_notices` | [Ask the host for a reason when declining](../8%20F11%20Rentals%20and%20Pricing/F11%20Ask%20the%20host%20for%20a%20reason%20when%20declining.md), [Cancel requests that nobody answers](../8%20F11%20Rentals%20and%20Pricing/F11%20Cancel%20requests%20that%20nobody%20answers.md) |
| **11.4** | locks the rate for the whole rental | column `rentals.locked_rate`, used by `compute_cost` and `extend_rental` | [Give a discount for long rentals](../8%20F11%20Rentals%20and%20Pricing/F11%20Give%20a%20discount%20for%20long%20rentals.md), [Save and show the price history of a node](../8%20F11%20Rentals%20and%20Pricing/F11%20Save%20and%20show%20the%20price%20history%20of%20a%20node.md) |
| **11.5** | shows rentals by state; the host sees requests and sessions | `my_rentals`, `host_requests`, `host_active`; `rentals/index.jsx`, `Sessions` in `HostRentals.jsx` | [Search and sort My rentals](../8%20F11%20Rentals%20and%20Pricing/F11%20Search%20and%20sort%20My%20rentals.md), [Show the host all finished rentals and the income](../8%20F11%20Rentals%20and%20Pricing/F11%20Show%20the%20host%20all%20finished%20rentals%20and%20the%20income.md), [Let the host end an active session](../8%20F11%20Rentals%20and%20Pricing/F11%20Let%20the%20host%20end%20an%20active%20session.md) |

Questions and answers: [Viva: F11 Rentals and Fixed Pricing](../4%20Viva/Viva%20-%20F11%20Rentals%20and%20Fixed%20Pricing.md)

## The other features

| SRS | Feature | Member |
|---|---|---|
| 1, 4, 8, 9 | Marketplace, AI estimate, job submission, training studio | Shakibul (23301399) |
| 2, 6, 10, 12 | Job queue, Google Drive workspaces, recovery, hardware verification | Junaed (23301371) |

---

Search words: srs requirement functional point number where is it in the code 23301352 feature 3 5 7 11 proof traceability

<!-- made by _build/build.py, edits here are lost -->
