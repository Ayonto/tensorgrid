%%page start | Start here | Start | begin how to use help method any question
This guide covers the features made by **Mehedi Hasan (23301352)**: Workspace Isolation (F3), Worker Agent and Telemetry (F5), Wallet, Escrow and Billing (F7), and Rentals with Fixed Pricing (F11). The SRS point list is here: [[srs]].

## How to use it in the test

1. Type words from the question in the search box, for example `discount`, `new column`, `chart`, `withdraw`.
2. Open a **recipe** (a tested change). Each one shows the file, the code to **find**, and the code to **paste**.
3. If no recipe fits exactly, open the closest one and change the names. [[method]] shows how to do that for any question.

Each recipe was applied alone to a clean copy of the project on 1 January 2027 and checked with automatic tests, in the browser, or both. Two recipes together were not tested.

## What to open first

| You need to… | Open |
|---|---|
| start the project | [[run]] |
| find a requirement such as 7.5 | [[srs]] |
| know which file to change | [[screen]] and [[features]] |
| build something completely new | [[g-crud]] |
| add one field to the booking form | [[f11-message]] |
| send a new value from the worker to the page | [[f5-power]] |
| understand React code | [[react]], [[javascript]] |
| fix a red error | [[errors]] |
| explain your code | the Viva pages, for example [[viva-general]] |

## Rules for pasting

- **FIND** text exists exactly once in the original file. In VS Code open the file with `Ctrl+P`, then press `Ctrl+F` and paste the FIND text.
- Always use the **Copy** button. It also copies the line breaks that are needed.
- **Add below**: put the cursor at the end of the last found line and paste.
- **Add above**: put the cursor at the very start of the first found line (press `Home` twice) and paste.
- **Replace**: select the whole FIND text and paste over it.
- Python uses spaces to understand blocks. Keep the spaces at the start of each line exactly as shown.
- Every recipe starts from the original project. If you already applied another recipe that changed the same line, the FIND text may look different. Then keep both changes. Example: `const DEFAULTS = { …, minRam: '', python: '' }`.

%%page srs | My SRS requirements, point by point | Start | srs requirement functional point number where is it in the code 23301352 feature 3 5 7 11 proof traceability
The SRS gives me (23301352) four features: **3, 5, 7 and 11**. Each point below has its place in the code and the recipes that change it.

Backend paths start with `backend/`, frontend paths with `frontend/src/features/`, and worker paths with `agent/`.

## 3 · Secure Workspace Isolation and Host File-System Protection

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **3.1** | gives each job one folder, the only place it may read and write | `JobWorkspace` in `agent/sandbox.py`: `<training folder>/…/job-<id>` | [[f3-size-limit]] |
| **3.2** | checks every path: "..", absolute paths, links that lead outside | `textual_reason`, `is_inside`, `resolve` in `agent/sandbox.py` | [[f3-search]], [[f3-summary]] |
| **3.3** | creates the folder first and keeps the job inside it | `create`, `write_file`, `run_python`; the job runs under `agent/guard_boot.py` | [[f3-size-limit]] |
| **3.4** | deletes the folder when the job ends, stops or crashes | `cleanup` in `__exit__`, `_remove_tree`; `cleanup_stale` after a crash | none, show it with `demo_sandbox.py` ([[viva-f3]]) |
| **3.5** | records each blocked attempt and stops the job after repeated ones | `report_violation`, `MAX_VIOLATIONS` in `routers/workspace.py`; table `workspace_violations`; page `workspace/WorkspaceSecurity.jsx` | [[f3-limit]], [[f3-severity]], [[f3-review]], [[f3-block-renter]], [[f3-days]] |

Questions and answers: [[viva-f3]]

## 5 · Host Worker Agent and Hardware Telemetry

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **5.1** | has a worker that connects with the node's API key | `Platform` in `agent/agent.py`; `get_agent_node` in `deps.py` reads the header `X-Agent-Key` | none, explain it with [[flow]] |
| **5.2** | reports GPU, VRAM, CPU, RAM and temperature; labels simulated values | `heartbeats` in `agent/agent.py`, `Sampler`, `read_nvidia`, `SimulatedGpu` in `agent/metrics.py`; `heartbeat` in `routers/telemetry.py` | [[f5-power]], [[f5-timing]] |
| **5.3** | sets online, offline, busy or throttled | `state_from_report`, `mark_offline` in `node_health.py` | [[f5-timing]], [[f5-status-log]], [[f5-edit-limit]] |
| **5.4** | shows current values, history and state to the host | `telemetry/Telemetry.jsx`, `telemetry/LineChart.jsx`; `GET /telemetry/nodes` | [[f5-vram-chart]], [[f5-range]], [[f5-stats]], [[f5-uptime]], [[f5-csv]], [[f5-temp-warning]] |
| **5.5** | creates and removes the job folder and enforces feature 3 | `run_job`, `_execute` in `agent/agent.py` use `JobWorkspace` | [[f3-size-limit]] |

Questions and answers: [[viva-f5]]

## 7 · Wallet, Escrow, and Compute Billing

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **7.1** | has one BDT wallet with history for both modes | `get_wallet`, `transactions` in `routers/wallet.py`; `wallet/index.jsx`, `wallet/Activity.jsx`; tables `wallets`, `transactions` | [[f7-date-filter]], [[f7-monthly]], [[f7-send]], [[f7-low-balance]] |
| **7.2** | adds credit with a sandbox payment and verifies it first | `checkout`, `_verify`, `reconcile` in `shurjopay.py`; `wallet/AddFunds.jsx` | [[f7-limits]], [[f7-voucher]] |
| **7.3** | holds the full cost before the rental starts, or refuses | `reserve_escrow` in `billing.py`, called by `rent_gpu` | [[f7-budget]] |
| **7.4** | charges per minute for real time, pays the host, returns the rest | `compute_cost`, `settle` in `billing.py` | [[f7-min-charge]], [[f7-fee]], [[f7-receipt]], [[f7-min-withdraw]] |
| **7.5** | extends a rental at the same rate and warns near the end | `extend_rental` in `routers/rentals.py`; `wallet/Escrow.jsx` | [[f11-ending-warning]] |
| **7.6** | stops billing at the last valid report when a rental ends early | `last_valid`, `settle`, `settle_if_due` in `billing.py` | [[f7-min-charge]], [[f11-host-end]] |
| **7.7** | records refunds and prevents double payments | `refund_charge`, `claim_request` in `billing.py`; table `billing_requests`; the unique `gateway_id` of a payment | [[f7-send]], [[f7-voucher]] |

The SRS says **SSLCommerz** in 7.2. The code uses the **shurjoPay Sandbox**. Be ready to explain that: [[viva-f7]].

## 11 · Node Rental and Fixed Hourly Pricing

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **11.1** | lets the host set the price and automatic or manual approval | `update_pricing` in `routers/rentals.py`; `PriceEditor` in `rentals/HostRentals.jsx`; table `node_booking_policies` | [[f11-price-history]] |
| **11.2** | lets a researcher rent for whole hours and shows the cost first | `RentalCreate` in `schemas.py`, `rent_gpu`; `rentals/Booking.jsx` | [[f11-max-hours]], [[f11-discount]], [[f11-message]], [[f11-max-active]], [[f11-rent-again]] |
| **11.3** | holds the money and confirms to both people | `reserve_escrow`, `_activate`, `_notify`; the bell `rentals/RentalUpdates.jsx`; table `rental_notices` | [[f11-decline-reason]], [[f11-expire-requests]] |
| **11.4** | locks the rate for the whole rental | column `rentals.locked_rate`, used by `compute_cost` and `extend_rental` | [[f11-discount]], [[f11-price-history]] |
| **11.5** | shows rentals by state; the host sees requests and sessions | `my_rentals`, `host_requests`, `host_active`; `rentals/index.jsx`, `Sessions` in `HostRentals.jsx` | [[f11-sort]], [[f11-host-history]], [[f11-host-end]] |

Questions and answers: [[viva-f11]]

## The other features

| SRS | Feature | Member |
|---|---|---|
| 1, 4, 8, 9 | Marketplace, AI estimate, job submission, training studio | Shakibul (23301399) |
| 2, 6, 10, 12 | Job queue, Google Drive workspaces, recovery, hardware verification | Junaed (23301371) |

%%page method | How to answer any question | Start | unknown question plan steps layers think approach
## The five questions to ask

1. **Does something new have to be saved?** → a new table or column (`backend/models.py`).
2. **Does the server have to check or calculate something?** → an endpoint (`backend/routers/…`) and a schema (`backend/schemas.py`).
3. **Does the user have to see or press something?** → a page (`frontend/src/features/…`).
4. **Who may do it?** → a guard: `get_current_user`, `require_host`, `require_admin`.
5. **How do I prove it works?** → show it in the browser, then refresh the page.

If the data is already on the screen, you usually only change the frontend (sorting, filtering, totals, charts).

## The path of every feature

| Step | File | What you write |
|---|---|---|
| 1. Table | `backend/models.py` | `class Something(Base):` with columns |
| 2. Input check | `backend/schemas.py` | `class SomethingIn(BaseModel):` with limits |
| 3. API | `backend/routers/nodes.py`, `jobs.py` or a new file | `@router.post("/…")` function |
| 4. Call the API | page `.jsx` | `await api('/…', { method: 'POST', body })` |
| 5. Show it | page `.jsx` | `{list.map((x) => <tr key={x.id}>…</tr>)}` |

Build in this order and test after each step: 1–3 in http://localhost:8000/docs, then 4–5 in the browser.

## Words in the question → recipe

| The question says | Recipe |
|---|---|
| filter, search, only show | [[f3-search]], [[f3-days]], [[f7-date-filter]], [[f11-sort]], [[f1-filter-ram]] |
| sort, order | [[f11-sort]], [[f1-sort]] |
| pages, limit | [[f1-pagination]] |
| add a field, store, save | [[f11-message]], [[f5-power]], [[f1-field-column]] |
| new table | [[f3-review]], [[f7-voucher]], [[f11-price-history]], [[g-crud]] |
| count, average, total, statistics | [[f3-summary]], [[f5-stats]], [[f7-monthly]] |
| chart, graph | [[f5-vram-chart]], [[f7-monthly]], [[g-bar-chart]] |
| price, discount, fee, tax | [[f11-discount]], [[f7-fee]], [[f7-min-charge]] |
| limit, rule, not allowed, validate | [[f11-max-hours]], [[f11-max-active]], [[f7-limits]], [[f7-budget]], [[f3-limit]] |
| history, log | [[f5-status-log]], [[f11-price-history]], [[f11-host-history]] |
| automatic, after some time | [[f11-expire-requests]], [[f5-timing]] |
| only admin, role | [[g-admin-page]] |
| export, download, print | [[f5-csv]], [[f7-receipt]] |
| warning, notification | [[f5-temp-warning]], [[f7-low-balance]], [[f11-ending-warning]] |
| new page, new tab | [[g-page]], [[f7-receipt]] |
| something the worker program does | [[f5-power]], [[f3-size-limit]] |
| complete new feature | [[g-crud]] |

## If you get stuck

Make the smallest version first: show a fixed text, then real data, then the button, then the checks. A small change that works is worth more than a large one that is broken. Save your work with Git before each new task: [[undo]].

%%page run | Run the project locally | Start | start run localhost backend frontend database hosted tidb sqlite practice sign in login install
You need two terminals. Keep both open.

## Terminal 1: backend

```powershell
cd G:\Tensorgrid\backend
python -m uvicorn main:app --reload --port 8000
```

`--reload` restarts the backend when you save a Python file. Check it: http://localhost:8000/health and http://localhost:8000/docs.

## Terminal 2: frontend

```powershell
cd G:\Tensorgrid\frontend
npm.cmd run dev
```

Open http://localhost:5173. The page updates by itself when you save a `.jsx` file.

## Which database am I using?

| | Hosted (normal) | Practice |
|---|---|---|
| Where | TiDB Cloud, shared with the live website and your team | one file, `backend/practice.db` |
| Set by | `backend/.env`, already set up | three terminal variables, see below |
| Internet needed | yes | no |
| GPUs online | only when a host's worker is running | yes, with `demo_data.py --live` |
| Safe to break | **no** | yes, use `--fresh` to start again |

The commands above use the **hosted** database. You do not need to change anything.

## Practice database

Use this to rehearse, to show running jobs without a GPU, or when there is no internet. Stop a running backend first.

**Terminal 3 first.** It creates fresh data, then keeps the GPUs online and one job training:

```powershell
cd G:\Tensorgrid\backend
$env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
python ..\MEH-docs\templates\demo_data.py --fresh --live
```

**Wait until it says that the practice data is ready.** Then start the backend in Terminal 1. It needs the same variables:

```powershell
cd G:\Tensorgrid\backend
$env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
python -m uvicorn practice_drive:app --app-dir ..\MEH-docs\templates --reload --port 8000
```

`practice_drive` is the normal backend with a pretend Google Drive, so workspaces and recovery work without Google. It refuses to start on the hosted database.

**Keep Terminal 3 open.** If it stops, no GPU reports any more, and after 30 seconds the backend ends the practice rental, as it would with a real host. Then stop the backend and run both commands again.

The variables only work in that terminal. **Close the terminal and open a new one to go back to the hosted database.**

In the practice data you find an active rental (RTX 4080), a waiting request (GTX 1650 SUPER), an interrupted job with two checkpoints (`whisper-finetune`), wallet history, and blocked accesses.

## Sign in

Because `DEV_LOGIN=true`, the local sign-in page shows a list of users under the Google button. In the practice data:

- **Shahriar Rahman**: researcher, owns the practice jobs
- **Rafiq Hasan**: host, owns the practice GPUs (switch to **Host** in the top bar)
- **Platform Admin**: admin

On the hosted database you act as real accounts. Sign in as yourself and do not change other people's data.

## New computer

```powershell
cd G:\Tensorgrid
python -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend ci
```

`backend\.env` is not in Git. Without it the backend stops with "DATABASE_URL is not set". Use the practice variables, or copy the file privately.

%%page checklist | Checklist before the test | Start | prepare before exam test day ready
**The day before**

- [ ] Open this guide with the internet switched off. It is one file and needs nothing else.
- [ ] Start the project with the hosted database, and once with the practice database ([[run]]).
- [ ] Do at least these five recipes by hand: [[f11-max-hours]], [[f7-low-balance]], [[f11-message]], [[f5-vram-chart]], [[g-crud]]. Undo them afterwards ([[undo]]).
- [ ] Read the Viva pages once.

**Just before**

- [ ] `git switch MEH-docs` and `git status` (no surprise changes).
- [ ] Backend, frontend, VS Code and this guide are open.
- [ ] You can sign in, and the page you will show has data.
- [ ] Decide: hosted database, or practice database for anything with new tables or columns.

**For every task**

- [ ] Commit or stash the last state first.
- [ ] Change → save → look at both terminals for red text → test in the browser → refresh the page.

%%page undo | Save and undo changes with Git | Start | git restore undo revert commit stash branch go back mistake
| I want to… | Command |
|---|---|
| see what I changed | `git status` and `git diff` |
| save a working state | `git add backend frontend` then `git commit -m "Add RAM filter"` |
| undo one file since the last commit | `git restore backend/routers/nodes.py` |
| put all changes aside for now | `git stash` |
| bring them back | `git stash pop` |
| delete a new file | delete it in VS Code |
| check my branch | `git branch --show-current` (it should say `MEH-docs`) |

`git restore` cannot be undone, so read the file name twice. In VS Code, `Ctrl+Z` also works on any file that is still open.

Commit only `backend` and `frontend`. Never commit `backend/.env`, because it contains passwords.

Undoing code does not undo the database. A new table stays there, empty and harmless. Remove it only if you are sure: [[sql]].

%%page errors | Common errors and how to fix them | Start | error fix bug red white page blank not working traceback 404 405 422 500 unknown column module not found
## Backend terminal

| Message | Reason and fix |
|---|---|
| `IndentationError`, `unexpected indent` | Wrong spaces at the start of a line. Use 4 spaces for each level. |
| `NameError: name 'X' is not defined` | The import is missing. Add X to `from models import …` or `from schemas import …`. |
| `ImportError: cannot import name 'X'` | The name is written differently, or the class is not saved yet. |
| `Unknown column 'nodes.location'` / `no such column` | The column is in `models.py` but not in the real table. Run `add_column.py`: [[f1-field-column]]. |
| `no such table` / `Table … doesn't exist` | Restart the backend. `create_all` makes new tables at start. |
| `address already in use` | The backend is already running in another terminal. |
| `DATABASE_URL is not set` | You are not using `.env`. See [[run]]. |
| `ModuleNotFoundError: No module named 'config'` | You are in the wrong folder. `cd G:\Tensorgrid\backend`. |
| `database is locked` (practice) | Two programs write at once. Try again. |

## Status codes in the browser

| Code | Meaning | Look at |
|---|---|---|
| 401 | not signed in | sign in again |
| 403 | signed in, but not allowed | `require_host`, `require_admin` |
| 404 | wrong address, wrong id, or not yours | spelling of the path; was the router included in `main.py`? |
| 405 | the path exists, but not for this method | `GET` or `POST`? |
| 409 | a rule of the program says no | the message explains it |
| 422 | wrong input | the message names the field; also happens when `/nodes/stats` is **below** `/nodes/{node_id}` |
| 500 | the Python code crashed | the last lines in the backend terminal |
| 502, "The server is not responding" | the backend is not running | Terminal 1 |

## Frontend

Press `F12` → **Console**. Read the first red line.

| Message | Reason and fix |
|---|---|
| white page | a JavaScript error, see the Console |
| `X is not defined` | the import is missing at the top of the file |
| `Cannot read properties of null (reading 'map')` | The data has not arrived yet. Write `data?.map(…)` or `(data \|\| []).map(…)`. |
| `Objects are not valid as a React child` | You put an object into the page. Show one field: `{user.full_name}`. |
| `Rendered more hooks than during the previous render` | `useState` is below an `if (…) return`. Move it to the top of the component. |
| `Each child in a list should have a unique "key"` | Add `key={item.id}` to the first tag inside `map`. |
| `Adjacent JSX elements must be wrapped` | Return one parent. Put `<>` and `</>` around them. |
| `Unexpected token` | A bracket, brace or comma is missing near that line. |
| typing in a box does nothing | `onChange` is missing or writes another key |
| button does nothing | Write `onClick={save}` or `onClick={() => save(id)}`, not `onClick={save(id)}`. |
| a new field is always empty | Add it in `_serialize` **and** in `NodePublic` or `JobOut`. |

Useful: `console.log(data)` in the component prints the value in the Console. `print(value)` in Python prints in the backend terminal.

%%page features | My features: files, API and tables | Map | which features are mine; which file feature list f3 f5 f7 f11 owner who made my work
| Feature | Backend | Frontend | Main tables |
|---|---|---|---|
| **F3** Workspace Isolation | `routers/workspace.py` | `features/workspace/WorkspaceSecurity.jsx` | `workspace_violations` |
| **F5** Worker and Telemetry | `routers/telemetry.py`, `node_health.py` | `features/telemetry/` Telemetry, LineChart | `node_telemetry`, `nodes` |
| **F7** Wallet and Billing | `routers/wallet.py`, `billing.py`, `shurjopay.py` | `features/wallet/` index, Activity, AddFunds, Escrow | `wallets`, `transactions`, `shurjopay_payments`, `billing_requests` |
| **F11** Rentals and Pricing | `routers/rentals.py` | `features/rentals/` index, Booking, HostRentals, RentalUpdates | `rentals`, `rental_notices`, `node_booking_policies` |

Backend paths start with `backend/`, frontend paths with `frontend/src/`.

## The worker program (`agent/`)

It runs on the host's PC, not on the server. It talks to the backend only with HTTP.

| File | What it does |
|---|---|
| `agent/agent.py` | starts, sends reports, fetches jobs and runs them |
| `agent/metrics.py` | reads the GPU with `nvidia-smi`, or makes labelled simulated values |
| `agent/sandbox.py` | the job's folder: create, check paths, delete (F3) |
| `agent/guard_boot.py` | blocks file access and programs from inside the job (F3) |
| `agent/execution.py` | Python environment and the running process (Shakibul, SRS 8) |
| `agent/hardware.py` | finds the PC's hardware (Junaed, SRS 12) |
| `agent/recovery.py` | saves the last checkpoint after a disconnect (Junaed, SRS 10) |
| `agent/demo_sandbox.py` | shows F3 without a server: `python demo_sandbox.py` |

After a change in `agent/`, restart the worker. The backend's `--reload` does not restart it.

## Made by my team members

The numbers are from the SRS. If a question is about one of these, say so. My features only use them.

- **Shakibul (Member 1)**: 1 marketplace and nodes, 4 AI estimate, 8 job submission, 9 training studio.
- **Junaed (Member 3)**: 2 training job queue, 6 Google Drive workspaces, 10 reliability and recovery, 12 hardware verification.

`routers/telemetry.py` also gives jobs to the worker (`next_job`, `control`, `finish_job`). That part belongs to SRS 8 and 2, but it is in my file because the worker calls it.

## Shared files

| File | Contains |
|---|---|
| `backend/main.py` | starts the API and includes every router |
| `backend/models.py` | all database tables |
| `backend/schemas.py` | the rules for input and output |
| `backend/deps.py` | who is signed in, and the host/admin guards |
| `backend/database.py`, `config.py` | connection and settings from `.env` |
| `frontend/src/App.jsx` | creates all page addresses |
| `frontend/src/core/registry.js` | collects the pages of each feature folder |
| `frontend/src/core/api.js` | `api()`, every request to the backend |
| `frontend/src/core/ui.jsx` | badges, alerts, popup, switch |
| `frontend/src/core/format.js` | money, dates |
| `frontend/src/styles.css` | colours and classes |

%%page screen | Where is this on the screen? | Map | which file change text find location page button label url address component
Quickest way: press `Ctrl+Shift+F` in VS Code and search for a word you see on the page.

| Page (address) | File in `frontend/src/features/` | Loads |
|---|---|---|
| Workspace Security (`/workspace-security`) | `workspace/WorkspaceSecurity.jsx` | `GET /workspace/violations` |
| Telemetry (`/host/telemetry`) | `telemetry/Telemetry.jsx` | `GET /telemetry/nodes`, `GET /telemetry/nodes/1` |
| · the node tiles | `NodeTile` in Telemetry | |
| · the gauges and current values | `Gauge`, `Current` in Telemetry | |
| · the charts | `telemetry/LineChart.jsx` | |
| Wallet (`/wallet`), host earnings (`/host/wallet`) | `Wallet` in `wallet/index.jsx` | `GET /wallet`, `/wallet/transactions`, `/wallet/payments` |
| · withdraw popup | `Withdraw` in `wallet/index.jsx` | `POST /wallet/withdraw` |
| Add funds (`/wallet/add-funds`) | `wallet/AddFunds.jsx` | `POST /wallet/add-funds` |
| Transactions (`/wallet/transactions`) | `Transactions` in `wallet/Activity.jsx` | `GET /wallet/transactions` |
| · names and colours of the types | `types` in `wallet/Activity.jsx` | |
| "Ending soon" warning, extend popup, countdown | `wallet/Escrow.jsx` | `GET /wallet/holds`, `POST /rentals/1/extend` |
| Booking (`/rentals/new/1`) | `rentals/Booking.jsx` | `GET /nodes/1`, `POST /rentals` |
| My rentals (`/rentals`) | `MyRentals` in `rentals/index.jsx` | `GET /rentals` |
| Pricing & Rentals (`/host/rentals`) | `rentals/HostRentals.jsx` | `GET /rentals/host/requests`, `/rentals/host/active` |
| · price form | `PriceEditor` in HostRentals | `PUT /rentals/host/nodes/1/pricing` |
| · requests and active sessions | `Sessions` in HostRentals | `POST /rentals/1/approve`, `/decline` |
| Bell in the top bar | `rentals/RentalUpdates.jsx` | `GET /rentals/notices` |
| Marketplace, GPU page, My Nodes (Shakibul) | `marketplace/` | `GET /nodes` |
| Jobs and studio (Shakibul), queue (Junaed) | `jobs/` | `GET /jobs` |
| Workspaces (Junaed) | `drive/` | `GET /workspaces` |
| Top bar, tabs, account menu | `core/Shell.jsx`; the tab names are in each feature's `index.jsx` | |
| Sign-in page | `core/SignIn.jsx` | |

`core/…` means `frontend/src/core/…`.

%%page flow | How the whole system works | Map | architecture flow diagram request lifecycle job status rental worker how it works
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

%%page api | All my API endpoints | Map | api list endpoints url method get post put delete patch swagger postman curl
Open http://localhost:8000/docs to try them. How to sign in there: [[test-api]].

## F3 · `backend/routers/workspace.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /workspace/violations` | signed in | blocked accesses on my nodes or by my jobs; filters `node_id, job_id, limit` |
| `POST /agent/violations` | worker | report a blocked access; the answer says if the job must stop |

## F5 · `backend/routers/telemetry.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /telemetry/nodes` | host | my nodes with the latest report |
| `GET /telemetry/nodes/{id}?minutes=30` | owner, admin | current values and history |
| `GET /agent/config` | worker | the training folder of this node |
| `POST /agent/heartbeat` | worker | send a report; the answer has the node's state |
| `GET /agent/jobs/next` | worker | take the next job (SRS 2 and 8) |
| `POST /agent/jobs/{id}/control` | worker | stop requests and remaining time |
| `POST /agent/jobs/{id}/finish` | worker | report the result |

"Worker" means: the header `X-Agent-Key` with the node's key, no user.

## F7 · `backend/routers/wallet.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /wallet` | signed in | balance, reserved money, earnings |
| `GET /wallet/holds` | signed in | escrow and time left of my open rentals |
| `GET /wallet/transactions?type=refund` | signed in | history |
| `POST /wallet/add-funds` | researcher | start a sandbox payment |
| `GET /wallet/payments` | signed in | my last payments |
| `POST /wallet/payments/{tran_id}/check` | owner | verify a payment again |
| `GET /wallet/shurjopay/return` | browser | return from the payment page |
| `POST /wallet/withdraw` | host | record a test withdrawal |

## F11 · `backend/routers/rentals.py`

| Method and path | Who | What it does |
|---|---|---|
| `POST /rentals` | researcher | rent a GPU and hold the money |
| `GET /rentals?status=active` | researcher | my rentals |
| `GET /rentals/{id}` | renter, host, admin | one rental |
| `POST /rentals/{id}/cancel` | renter | cancel |
| `POST /rentals/{id}/extend` | renter | add hours at the same rate |
| `POST /rentals/{id}/complete` | renter, host, admin | end and bill |
| `POST /rentals/{id}/refund` | admin | reverse a wrong charge |
| `GET /rentals/host/requests` | host | waiting requests |
| `GET /rentals/host/active` | host | active sessions |
| `POST /rentals/{id}/approve`, `/decline` | host | answer a request |
| `PUT /rentals/host/nodes/{id}/pricing` | host | price, automatic approval, accept rentals |
| `GET /rentals/notices`, `POST /rentals/notices/{id}/read` | signed in | messages in the bell |

%%page tables | Database tables and columns | Map | database schema table column models erd foreign key relation primary key
All tables are classes in `backend/models.py`. These are the ones my features use.

%%TABLES%%

## Relations in simple words

- One **user** has one **wallet**, and one wallet has many **transactions**. `transactions.wallet_id → wallets.id`
- One **node** has many **rentals**. `rentals.node_id → nodes.id`. The researcher is `rentals.renter_id → users.id`.
- One **rental** has one rate (`locked_rate`) and many transactions: escrow, charge, refund. `transactions.rental_id` is the rental.
- One **node** has many reports in **node_telemetry**, one every 10 seconds, for 24 hours.
- One **job** can have many **workspace_violations**.
- One **rental** has several **rental_notices**, one for each person and event.

Create a new table: [[g-crud]]. Add a column: [[f1-field-column]]. Look at the data: [[sql]].

%%page sql | See and change data with SQL | Map | sql query select join group by update delete drop table show data database viewer alter
`sql.py` uses the same database as the terminal it runs in, and only reads unless you add `--write`. It hides keys and tokens.

```powershell
cd G:\Tensorgrid\backend
python ..\MEH-docs\templates\sql.py tables
python ..\MEH-docs\templates\sql.py columns nodes
python ..\MEH-docs\templates\sql.py "SELECT id, gpu_model, hourly_rate FROM nodes WHERE vram_gb >= 16 ORDER BY hourly_rate"
```

## Queries you may be asked for

```sql
-- jobs per status
SELECT status, COUNT(*) AS total FROM jobs GROUP BY status;

-- every node with its host's name (JOIN)
SELECT n.id, n.gpu_model, u.full_name FROM nodes n JOIN users u ON u.id = n.host_id;

-- hosts with more than one node (HAVING)
SELECT host_id, COUNT(*) AS nodes FROM nodes GROUP BY host_id HAVING COUNT(*) > 1;

-- jobs with GPU name (two JOINs)
SELECT j.name, j.status, n.gpu_model FROM jobs j
JOIN rentals r ON r.id = j.rental_id JOIN nodes n ON n.id = r.node_id;

-- nodes that were never rented (LEFT JOIN)
SELECT n.id, n.gpu_model FROM nodes n LEFT JOIN rentals r ON r.node_id = n.id WHERE r.id IS NULL;

-- nodes that cost more than the average (subquery)
SELECT gpu_model, hourly_rate FROM nodes WHERE hourly_rate > (SELECT AVG(hourly_rate) FROM nodes);

-- last 5 log pieces of job 1
SELECT sequence, stream, content FROM job_logs WHERE job_id = 1 ORDER BY sequence DESC LIMIT 5;
```

## Change the structure

```sql
ALTER TABLE nodes ADD COLUMN location VARCHAR(100) NULL;
CREATE INDEX ix_nodes_vram ON nodes (vram_gb);
DROP TABLE user_notes;
```

For a new column, use `add_column.py` instead, because it checks the names first.

**The hosted database belongs to the whole team and the live website.** A new table or a new column that allows NULL is safe. Renaming or deleting a column breaks the live website. Use the practice database for everything else.

%%page react | React for beginners, with this project | Learn | react jsx component props state usestate useeffect hook map conditional event learn basics
A page is a JavaScript function that returns HTML-like code (JSX). When its data changes, React calls the function again and updates the screen.

## A complete small page

```jsx
import { useState } from 'react'                          // 1. imports
import { Alert, Loading } from '../../core/ui'
import { useFetch } from '../../core/useFetch'

export default function GpuList() {                       // 2. the component: name starts with a capital letter
  const { data, error } = useFetch('/nodes')              // 3. load data from the API
  const [word, setWord] = useState('')                    // 4. a value that can change

  if (error) return <Alert>{error}</Alert>
  if (!data) return <Loading />

  const shown = data.filter((n) => n.gpu_model.toLowerCase().includes(word.toLowerCase()))

  return (                                                // 5. what you see
    <div className="card">
      <input className="input" value={word} onChange={(e) => setWord(e.target.value)} />
      {shown.length === 0 && <p>Nothing found.</p>}
      <ul>{shown.map((n) => <li key={n.id}>{n.gpu_model}: {n.hourly_rate}</li>)}</ul>
    </div>
  )
}
```

## The rules

| You want | You write |
|---|---|
| show a value | `{node.gpu_model}` |
| a value that changes | `const [open, setOpen] = useState(false)` |
| change it | `setOpen(true)`, never `open = true` |
| change one key of an object | `setForm({ ...form, name: 'New' })` |
| add to a list | `setList([...list, item])` |
| remove from a list | `setList(list.filter((x) => x.id !== id))` |
| show only if true | `{open && <p>Hello</p>}` |
| this or that | `{open ? <p>Open</p> : <p>Closed</p>}` |
| repeat for a list | `{list.map((x) => <li key={x.id}>{x.name}</li>)}` |
| button | `<button onClick={() => save(5)}>Save</button>` |
| text box | `<input value={name} onChange={(e) => setName(e.target.value)} />` |
| CSS class | `className="card"` (not `class`) |
| inline style | `style={{ marginTop: 10, color: 'red' }}` |
| link to a page | `<Link to="/jobs">Jobs</Link>` |
| go to a page in code | `const navigate = useNavigate()` … `navigate('/jobs')` |
| id from the address | `const { nodeId } = useParams()` |
| comment in JSX | `{/* text */}` |

## Props: give values to a component

```jsx
function Price({ amount, unit = 'hr' }) {
  return <b>{amount} / {unit}</b>
}

<Price amount={95} />
<Price amount={2000} unit="day" />
```

## useEffect: do something after drawing

```jsx
useEffect(() => { document.title = 'Jobs' }, [])            // once, when the page opens
useEffect(() => { console.log(word) }, [word])              // every time word changes
useEffect(() => {
  const timer = setInterval(reload, 5000)                   // every 5 seconds
  return () => clearInterval(timer)                         // stop when the page closes
}, [reload])
```

## Hooks must be at the top

`useState`, `useEffect` and `useFetch` must come before any `if (…) return`. If the page already returns early (NodeDetail, JobDetail), make a small new component and put the hook there, as [[f1-cost-calculator]] does.

## Save a form

```jsx
const save = async (e) => {
  e.preventDefault()                          // do not reload the page
  setProblem(null)
  try {
    await api('/notes', { method: 'POST', body: { title } })
    reload()                                  // from useFetch
  } catch (err) {
    setProblem(err.message)                   // show with <Alert>{problem}</Alert>
  }
}
return <form onSubmit={save}> … <button className="btn btn-primary">Save</button></form>
```

Every control with its state: [[g-form-kit]].

%%page javascript | JavaScript cheat sheet | Learn | javascript js array map filter sort reduce find string number date async await arrow function template
If you know Python:

| Python | JavaScript |
|---|---|
| `x = 5` | `const x = 5` (or `let x = 5` if it changes) |
| `def add(a, b): return a + b` | `const add = (a, b) => a + b` |
| `None`, `True`, `False` | `null`, `true`, `false` |
| `a == b`, `a != b` | `a === b`, `a !== b` |
| `and`, `or`, `not` | `&&`, `\|\|`, `!` |
| `f"Hello {name}"` | `` `Hello ${name}` `` |
| `x if ok else y` | `ok ? x : y` |
| `len(items)` | `items.length` |
| `items[-1]` | `items[items.length - 1]` |
| `"a" in items` | `items.includes('a')` |
| `d["key"]` | `d.key` or `d['key']` |
| `d.get("a")` | `d?.a` (no error if d is null) |
| `x or "default"` | `x \|\| 'default'`, or `x ?? 'default'` (only for null) |
| `[f(x) for x in items]` | `items.map((x) => f(x))` |
| `[x for x in items if x.ok]` | `items.filter((x) => x.ok)` |
| `sum(x.n for x in items)` | `items.reduce((sum, x) => sum + x.n, 0)` |
| `next(x for x in items if …)` | `items.find((x) => …)` |
| `any(…)`, `all(…)` | `items.some((x) => …)`, `items.every((x) => …)` |
| `max(numbers)` | `Math.max(...numbers)` |
| `sorted(items, key=…)` | `[...items].sort((a, b) => a.price - b.price)` |
| `int("5")`, `str(5)` | `Number('5')`, `String(5)` |
| `round(x, 2)` | `x.toFixed(2)` (gives text) |
| `print(x)` | `console.log(x)` |
| `try: … except:` | `try { … } catch (e) { … }` |
| `raise ValueError("x")` | `throw new Error('x')` |
| `# comment` | `// comment` |

## Sort

```js
[...list].sort((a, b) => a.price - b.price)              // numbers, low to high
[...list].sort((a, b) => b.price - a.price)              // high to low
[...list].sort((a, b) => a.name.localeCompare(b.name))   // text A to Z
```

`[...list]` makes a copy first, because `sort` changes the list itself.

## Group and count

```js
const count = {}
for (const job of jobs) count[job.status] = (count[job.status] || 0) + 1
// { completed: 4, failed: 1 }
Object.entries(count)        // [['completed', 4], ['failed', 1]]
```

## Dates

The API sends UTC times without "Z". Always use the helpers in `core/format.js`:

```js
import { bdt, dateTime, timeAgo, toDate } from '../../core/format'
dateTime(job.created_at)      // 5 Jan 2027, 14:30
timeAgo(job.created_at)       // 3 min ago
toDate(a) - toDate(b)         // difference in milliseconds
bdt(95)                       // ৳95
```

## Waiting for the API

`api()` takes time, so write `await`, and `async` before the function: `const load = async () => { const nodes = await api('/nodes') }`.

%%page call-api | Call the API from React | Learn | fetch api get post put delete usefetch usesnapshot loading error reload connect frontend backend
```jsx
import { api } from '../../core/api'
import { useFetch } from '../../core/useFetch'
import { useSnapshot } from '../wallet/useSnapshot'
```

| Need | Code |
|---|---|
| load once | `const { data, error, loading, reload } = useFetch('/jobs')` |
| load again when a filter changes | `useFetch('/nodes?q=' + encodeURIComponent(word))` |
| load every 5 seconds | `const { data, error, reload } = useSnapshot(['/jobs'], 5000)`, then `data?.[0]` |
| two lists together | `useSnapshot(['/nodes', '/jobs'])`, then `data?.[0]` and `data?.[1]` |
| send new data | `await api('/notes', { method: 'POST', body: { title } })` |
| change | `await api('/notes/5', { method: 'PATCH', body: { done: true } })` |
| delete | `await api('/notes/5', { method: 'DELETE' })` |

- `useFetch` gives `data` directly. `useSnapshot` gives a **list** of answers, so use `data?.[0]`.
- `data` is `null` until the answer arrives. Use `data?.length` or `if (!data) return <Loading />`.
- Write the path without `/api`. The helper adds it, and also the session token.
- Errors: `try { … } catch (e) { setProblem(e.message) }`. The message is the `detail` text from FastAPI.

%%page fastapi | FastAPI cheat sheet | Learn | fastapi python backend router decorator depends query path body response status code httpexception
```python
@router.get("/{node_id}/cost", summary="Text for Swagger")     # method and address
def node_cost(
    node_id: int,                                              # from the address
    hours: int = Query(default=1, ge=1, le=100),               # from ?hours=3
    db: Session = Depends(get_db),                             # database
    user: User = Depends(get_current_user),                    # who is signed in
):
    node = db.get(Node, node_id)
    if node is None:
        raise HTTPException(status_code=404, detail="Node not found.")
    return {"total": float(node.hourly_rate) * hours}          # becomes JSON
```

| Need | Code |
|---|---|
| JSON body | `payload: NodeCreate` (a class from `schemas.py`) |
| all values as a dict | `payload.model_dump()` |
| only the values that were sent | `payload.model_dump(exclude_unset=True)` |
| any signed-in user | `user: User = Depends(get_current_user)` |
| only hosts / only admins | `Depends(require_host)` / `Depends(require_admin)` |
| stop with an error | `raise HTTPException(409, "Text for the user")` |
| answer 201 | `@router.post("", status_code=201)` |
| fix the shape of the answer | `response_model=NodePublic` |
| new router file | `router = APIRouter(prefix="/notes", tags=["Notes"])`, and in `main.py` `app.include_router(notes.router)` |

**Order matters.** `/nodes/stats` must be written above `/nodes/{node_id}`. Otherwise FastAPI reads "stats" as an id and answers 422.

**`response_model` removes unknown fields.** If a new field does not reach the browser, add it to the schema too.

%%page sqlalchemy | Database code cheat sheet (SQLAlchemy) | Learn | sqlalchemy query filter join insert update delete commit model column relationship count sum order limit
## Read

| Need | Code |
|---|---|
| one row by id | `db.get(Node, 5)` (or `None`) |
| all | `db.query(Node).all()` |
| with a condition | `db.query(Node).filter(Node.vram_gb >= 16).all()` |
| equal, short form | `db.query(Node).filter_by(host_id=3).all()` |
| first one | `….first()` |
| AND | `.filter(A, B)` |
| OR | `.filter(A \| B)` with brackets around each part |
| one of several | `Node.status.in_(("online", "busy"))` |
| not one of | `Node.status.notin_(("removed",))` |
| text search | `Node.gpu_model.ilike(f"%{q}%")` |
| is empty | `Job.finished_at.is_(None)` |
| between | `Job.created_at.between(start, end)` |
| sort | `.order_by(Node.hourly_rate.desc())` |
| limit and skip | `.limit(10).offset(20)` |
| count | `.count()` |
| sum, average | `db.query(func.sum(Job.duration_seconds)).scalar()` with `from sqlalchemy import func` |
| group | `db.query(Job.status, func.count(Job.id)).group_by(Job.status).all()` |
| join | `db.query(Job, User).join(User, User.id == Job.user_id).all()` gives pairs |

## Change

```python
note = Note(title="Hi", user_id=user.id)     # insert
db.add(note)
db.commit()
db.refresh(note)                              # now note.id is filled

note.title = "New"                            # update
db.commit()

db.delete(note)                               # delete one
db.query(Note).filter_by(user_id=3).delete()  # delete many
db.commit()                                   # without commit nothing is saved
```

## A table

```python
class Note(Base):
    __tablename__ = "user_notes"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(120), nullable=False)
    price = Column(Numeric(12, 2), default=0)       # money: never Float
    done = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
```

Types: `Integer`, `String(100)`, `Text`, `Boolean`, `DateTime`, `Numeric(12, 2)`, `Float`, `JSON`. MySQL and TiDB need a length for `String`.

`Base.metadata.create_all()` runs when the backend starts. It **creates missing tables** but never changes an old one. Old tables: [[f1-field-column]].

%%page validation | Check input (Pydantic) | Learn | validation pydantic field required min max length regex pattern email phone error message validator
```python
class ReviewIn(BaseModel):
    stars: int = Field(ge=1, le=5)                                  # required, 1 to 5
    title: str = Field(min_length=3, max_length=100)                # required text
    comment: str | None = Field(default=None, max_length=500)       # optional
    level: Literal["low", "normal", "high"] = "normal"              # only these words
    phone: str = Field(pattern=r"^01[3-9]\d{8}$")                   # Bangladeshi mobile number
    email: str = Field(pattern=r"^\S+@\S+\.\S+$")
    price: Decimal = Field(gt=0, le=100000, decimal_places=2)
    tags: list[str] = Field(default=[], max_length=5)               # at most 5 items
```

Own rule for one field:

```python
    @field_validator("title")
    @classmethod
    def _no_numbers(cls, value):
        if any(c.isdigit() for c in value):
            raise ValueError("The title cannot contain numbers.")
        return value.strip()
```

Rule between two fields (must be inside the class, after the fields):

```python
    @model_validator(mode="after")
    def _dates(self):
        if self.end <= self.start:
            raise ValueError("The end must be after the start.")
        return self
```

The user sees the text automatically: FastAPI answers 422, and `core/api.js` makes it readable. A rule that needs the **database** (for example "name already used") belongs in the endpoint with `HTTPException(409, …)`.

Working examples: [[f1-rule-ram-vram]], [[f1-change-limits]], [[f8-unique-name]].

%%page ui | Ready-made UI parts and CSS classes | Learn | css class button card table badge alert modal popup grid layout style component ui kit
## Components from `core/ui.jsx`

```jsx
import { Alert, Confirm, CopyButton, Empty, Loading, StatusBadge, Switch } from '../../core/ui'

<Alert>{problem}</Alert>                              {/* red; hidden when empty */}
<Alert kind="ok">Saved.</Alert>                       {/* ok green · warn orange · info blue */}
<Loading label="Loading jobs…" />
<Empty title="No jobs yet">Create your first job.</Empty>
<StatusBadge status="running" />
<Switch on={open} onChange={setOpen} label="Open" />
<CopyButton text="hello" label="Copy" />
{asking && (
  <Confirm title="Delete it?" danger confirmLabel="Delete" onCancel={() => setAsking(false)} onConfirm={remove}>
    <p>This cannot be undone.</p>
  </Confirm>
)}
```

## Classes

| Need | Code |
|---|---|
| buttons | `btn btn-primary`, `btn btn-outline`, `btn btn-ghost`, `btn btn-danger`; add `btn-sm`, `btn-lg` or `btn-block` |
| white box | `card`; table box: `panel` |
| space between children | `card stack` |
| columns | `grid cols-2`, `grid cols-3`, `grid cols-4` |
| left and right | `between` |
| in a row | `row gap-sm` |
| inputs | `input`, `select`, `input-group` with `<span className="prefix">৳</span>` |
| label with input | `<div className="field"><label>…</label><input className="input" /></div>` |
| number card | `<div className="kpi"><div className="label">Jobs</div><div className="val">5</div></div>` |
| round filter button | `chip sm`, selected: `chip sm on` |
| coloured label | `badge ok`, `badge busy`, `badge err`, `badge info`, `badge off` |
| small heading | `section-title` |
| grey text | `muted`, help text: `help` |
| table | `<div className="panel table-wrap"><table className="table">…` |
| page heading | `<div className="page-head"><div><h1>Title</h1><p>Text</p></div></div>` |

%%page test-api | Test the API (Swagger, Postman) and run the tests | Learn | swagger postman test authorize token pytest run tests curl x-user-id
## Swagger

1. Open http://localhost:8000/docs.
2. Find `POST /auth/dev-login` → **Try it out** → `{"user_id": 2}` → **Execute**.
3. Copy the `token` from the answer.
4. Press **Authorize** at the top and paste it.

The ids in the practice data are 1 admin, 2 researcher, 3 host. On the hosted database, use your own account.

## Postman or PowerShell

With `DEV_LOGIN=true`, the header `X-User-Id` is enough:

```powershell
(Invoke-RestMethod http://localhost:8000/nodes -Headers @{ 'X-User-Id' = '2' }) | Select-Object id, gpu_model, hourly_rate
```

```powershell
$body = @{ hourly_rate = 110 } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/nodes/1 -Method Put -Headers @{ 'X-User-Id' = '3' } -ContentType 'application/json' -Body $body
```

The second example changes data. Use it with the practice database.

## Automatic tests

They use their own temporary database, never the hosted one.

```powershell
cd G:\Tensorgrid\backend
python -m pytest tests/test_f11_rentals.py -q
```

My test files: `test_f3_workspace.py`, `test_f5_telemetry.py`, `test_f7_billing.py`, `test_f7_payments.py`, `test_f11_rentals.py`. The worker's tests are in `agent/`: run `python -m pytest -q` there.

## Write a test

Add this at the end of `backend/tests/test_f11_rentals.py`:

```python
def test_zero_hours_are_refused(client, listing):
    renter, node = listing[1], listing[2]
    answer = client.post("/rentals", headers=renter, json={"node_id": node, "hours": 0})
    assert answer.status_code == 422
```

%%page no-gpu | Show jobs and GPUs without a real GPU | Learn | demo no gpu offline simulate worker telemetry running job practice live
- With the **practice database** and `demo_data.py --live` you have 8 GPUs, one active rental, a queue with 3 jobs, and the job `live-resnet-demo`, which prints a new loss every 5 seconds. See [[run]].
- With the **hosted database** the GPUs are online only while a host's worker runs on a PC with an NVIDIA GPU.
- The practice backend has a pretend Google Drive, so workspaces, the **New job** form, downloads and recovery also work. Connecting a new Google account needs internet and the hosted setup.
- In practice mode, buttons that need a worker behave like this: **Stop job** works for `live-resnet-demo` after about 5 seconds, and waiting jobs never start.
- **AI estimates** need internet and the Gemini key in `.env`.

To test a rule without the page, use Swagger or a small pytest: [[test-api]].

%%page viva-general | Viva: the whole project | Viva | viva question explain architecture stack why react fastapi tidb security authentication token cors
**What is TensorGrid?**
A marketplace for GPU time. Hosts list their PCs, researchers rent them by the hour and run Python training on them. Files and results stay in the researcher's Google Drive.

**Which technologies do you use?**
React 18 with Vite in the frontend, FastAPI in the backend, SQLAlchemy to talk to the database, and TiDB Cloud, which speaks the MySQL language. The worker on the host's PC is a Python program.

**Is this MVC?**
The same idea in layers: `models.py` is the model, the React pages are the view, and the routers are the controllers.

**How does the frontend talk to the backend?**
With HTTP and JSON (a REST API). In development, Vite sends `/api/...` to port 8000, so the browser sees one address and there is no CORS problem.

**How does sign-in work?**
The user signs in with Google. The server creates a random session token, and the database keeps only its SHA-256 hash. The browser sends the token with each request in the `Authorization` header.

**Authentication or authorization?**
Authentication: who are you (`get_current_user`, 401). Authorization: what may you do (`require_host`, `require_admin`, ownership checks, 403 or 404).

**Why does the API say 404 and not 403 for another person's job?**
So nobody can find out which job ids exist.

**How are you protected against SQL injection?**
SQLAlchemy sends values separately from the SQL text. We never join user input into a query.

**And XSS?**
React shows values as text, not as HTML.

**What happens when two people do something at the same moment?**
The code locks the row (`with_for_update`) before it changes a node, rental or queue, so the second request waits and then sees the new state.

**Why store money as `Numeric` and not `Float`?**
Float cannot store 0.1 exactly. Small errors would add up.

**Why UTC times?**
Servers and users are in different time zones. We store UTC and show local time in the browser.

**How did three people work together?**
Each feature has its own router and its own frontend folder. `registry.js` finds the folders automatically, so we rarely edit the same file.

%%page viva-f3 | Viva: F3 Workspace Isolation | Viva | viva f3 sandbox isolation folder path violation audit hook security host files question explain
**What is the goal?**
A stranger's code runs on the host's PC. It must not read or change the host's files.

**How do you isolate a job?**
Three layers. Each job gets its own folder. Every path that the worker uses is checked by `resolve()`. And the job's Python process runs under `guard_boot.py`, which sees each file access and stops the ones that go outside.

**How does the guard see file access?**
Python has audit hooks (`sys.addaudithook`, PEP 578). Python calls our function before it opens a file, lists a folder or starts a program. Our function raises `PermissionError` when the path is outside. A hook cannot be removed again.

**Which paths are refused?**
Absolute paths, paths with "..", and links that lead outside. For links, we follow the link with `realpath` and then compare the real path with the job's folder.

**Why not only check for ".." in the text?**
A link inside the folder can point to `C:\Users` without "..". So the text check alone is not enough.

**What may a job still read?**
Its own folder, the Python installation, and a short list of public system files that libraries need. It can never write there.

**What happens on a blocked attempt?**
The access fails, and the worker reports it to `POST /agent/violations`. The third attempt stops the job.

**Why is the limit checked twice?**
The worker stops the process at once. The server counts in its own database, so the record is also there when the worker stops.

**When is the folder deleted?**
Always at the end, because `JobWorkspace` is a context manager (`with`). `__exit__` also runs after an error or a stop. After a power cut, `cleanup_stale` deletes old folders when the worker starts.

**Why your own delete function and not `shutil.rmtree`?**
`_remove_tree` never follows a link. It deletes the link and not the files behind it.

**Is it perfect?**
No, and we say so in the code. The guard covers Python file access. Compiled code that a job brings along could go around it. A production system would add a container or a separate user account.

**Can you show it?**
Yes, without a server: `cd G:\Tensorgrid\agent`, then `python demo_sandbox.py`.

%%page viva-f5 | Viva: F5 Worker Agent and Telemetry | Viva | viva f5 worker agent heartbeat telemetry offline throttled busy nvidia-smi simulated question explain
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

%%page viva-f7 | Viva: F7 Wallet, Escrow and Billing | Viva | viva f7 wallet escrow billing refund shurjopay sslcommerz transaction double charge lock decimal question explain
**What is escrow here?**
The full cost is moved from `balance` to `reserved` before the rental starts. The researcher cannot spend it twice, and the host knows that the money exists.

**Give an example with numbers.**
5 hours at ৳100: ৳500 are held. The host disconnects after 3 hours: ৳300 are charged and go to the host, and ৳200 return to the researcher.

**How is the cost calculated?**
Full minutes between the start and the last valid report, times the locked rate, divided by 60, rounded once to 0.01 (`compute_cost`). A partial minute is never rounded up.

**What is a valid report?**
A report from the worker during the rental that is not simulated (`last_valid`).

**The SRS says SSLCommerz. Why shurjoPay?**
Be honest: the code uses the shurjoPay Sandbox, the SRS names SSLCommerz. Both are Bangladeshi payment gateways, and the flow is the same: create an order, send the user to the payment page, verify on the server, then add credit. Only `shurjopay.py` and the texts in the page would change. If your team has a reason for the choice, say it here.

**How do you know that a payment is real?**
The browser's return is not trusted. The server asks shurjoPay itself (`_verify`) and compares order number, amount, currency and status. Only then is credit added.

**How do you prevent double credit?**
The payment row is locked, a verified payment is never used again, and the gateway's id is unique in the database.

**And double charging after a double click?**
Each form sends a random `request_id`. It is a key in `billing_requests`, so the second request gets 409 (`claim_request`).

**What if two requests use the same wallet at the same moment?**
The wallet row is locked with `SELECT … FOR UPDATE`. The second request waits and then sees the new balance. All code locks in the same order (node, rental, wallets), so there is no deadlock.

**Why `Decimal` and not `float`?**
Float cannot store 0.1 exactly. With money, small errors add up.

**Why a transactions table if the wallet has a balance?**
The table is the history (a ledger). Each row has the amount and the balance after it, so every change can be explained.

**What is a reversal?**
An admin returns a wrong charge. The researcher gets a `refund`, the host a `reversal`. Old rows are never changed or deleted.

**Is a withdrawal real?**
No. It only records a test withdrawal and reduces the balance. Only earnings can be withdrawn, not money that was added.

%%page viva-f11 | Viva: F11 Rentals and Fixed Pricing | Viva | viva f11 rental price locked rate approval booking escrow notification extend question explain
**Show the path of a rental.**
Booking page → `POST /rentals` → `rent_gpu` locks the node, checks that it can be rented, holds the money, saves the rate → automatic approval: `active`; manual approval: `requested` → the host accepts or declines → at the end `settle` creates the bill.

**Which states are there?**
`requested`, `active`, `completed`, `cancelled` and `interrupted`.

**What does "locked rate" mean?**
The price is copied from the node to `rentals.locked_rate` at booking. The host can change the node's price later, but this rental keeps its rate, also when it is extended.

**What if the price changes while I read the booking page?**
The browser sends the price it showed (`expected_rate`). If it is different now, the server answers 409 and asks to review the new price.

**When can a node be rented?**
It must be verified, online, open for rentals, not rented, and must have a recent real report (`require_available`).

**What if two researchers book the same GPU at the same moment?**
The node row is locked. The second request waits, then finds an active rental and gets "Node is already rented".

**Why is the money held before the host accepts?**
Otherwise the researcher could spend it elsewhere. If the host declines or the researcher cancels, all of it returns.

**Only whole hours. Why charge per minute then?**
Booking in hours keeps planning and escrow simple. Billing per minute is fair when a rental ends early.

**How do both people get the confirmation?**
`_notify` writes one row per person in `rental_notices`. The bell asks every 15 seconds and shows unread ones.

**Why is automatic approval in its own table?**
The table `node_booking_policies` was added later. `create_all` creates new tables but never changes old ones, so nothing had to be changed in the shared database.

**How can I extend?**
`extend_rental` holds more money at the same rate and moves the end time. A warning appears in the last 5 minutes.

%%page not-built | Limits of my features, and likely questions | Viva | missing not implemented gap limits sslcommerz likely question honest
Everything in SRS 3, 5, 7 and 11 has its place in the code ([[srs]]). One name is different, and there are limits that a teacher can ask about.

| Point | Now | What to say or do |
|---|---|---|
| 7.2 payment gateway | shurjoPay Sandbox, the SRS says SSLCommerz | [[viva-f7]] has an answer |
| 3.2 native code | the guard covers Python and ctypes, not compiled code | say that a container would be the next step |
| 3 folder size | a job can fill the disk | [[f3-size-limit]] |
| 11.3 unanswered requests | they wait, and the money stays held, until someone answers | [[f11-expire-requests]] |
| 11.5 end a session as host | the API allows it, but there is no button | [[f11-host-end]] |
| 5.3 state history | only the current state is saved | [[f5-status-log]] |

These are good "add this" questions. Practise two or three of them until you can do them without reading every line.
