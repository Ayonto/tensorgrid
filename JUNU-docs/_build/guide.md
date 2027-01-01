%%page start | Start here | Start | begin how to use help method any question
This guide covers the features made by **Junaed Ahmed (23301371)**: Training Job Queue (F2), Google Drive Workspaces (F6), Reliability and Recovery (F10), and Hardware Verification (F12). The SRS point list is here: [[srs]].

## How to use it in the test

1. Type words from the question in the search box, for example `reorder`, `new column`, `zip`, `checkpoint`.
2. Open a **recipe** (a tested change). Each one shows the file, the code to **find**, and the code to **paste**.
3. If no recipe fits exactly, open the closest one and change the names. [[method]] shows how to do that for any question.

Each recipe was applied alone to a clean copy of the project on 1 January 2027 and checked with automatic tests, in the browser, or both. Two recipes together were not tested. Google Drive was replaced by a pretend Drive in these checks.

## What to open first

| You need to… | Open |
|---|---|
| start the project | [[run]] |
| find a requirement such as 10.3 | [[srs]] |
| know which file to change | [[screen]] and [[features]] |
| build something completely new | [[g-crud]] |
| add one field to a workspace | [[f6-description]] |
| verify one more specification | [[f12-os]] |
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

%%page srs | My SRS requirements, point by point | Start | srs requirement functional point number where is it in the code 23301371 feature 2 6 10 12 proof traceability
The SRS gives me (23301371) four features: **2, 6, 10 and 12**. Each point below has its place in the code and the recipes that change it.

Backend paths start with `backend/`, frontend paths with `frontend/src/features/`, and worker paths with `agent/`.

## 2 · Training Job Queue Management

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **2.1** | takes many jobs into the queue of an active rental | `create_job` in `routers/jobs.py` calls `enqueue` in `job_queue.py` | [[f8-limit-queue]], [[q-priority]] |
| **2.2** | shows position, name, time and status | `get_queue` in `routers/jobs.py`; `QueuePanel` in `jobs/JobQueue.jsx` | [[q-stats]] |
| **2.3** | reorders jobs that have not started | `order_queue`; `move` and the arrow buttons in `JobQueue.jsx` | [[q-drag]], [[q-move-top]], [[q-sort]] |
| **2.4** | starts the next job when enough time remains | `next_job` in `routers/telemetry.py`; `min_remaining_minutes` in `rental_queues` | [[q-start-later]], [[q-defaults]] |
| **2.5** | pauses and resumes | `update_queue`; column `paused` | [[q-start-later]] |
| **2.6** | continues or pauses after a failed job | `pause_after_failure` in `job_queue.py` | [[q-fail-limit]], [[q-defaults]] |
| **2.7** | removes one waiting job | `remove_pending` | [[q-clear]] |
| **2.8** | starts nothing after the rental ends and tells the user | `close_waiting` in `job_queue.py`; notice `queue_ended` in the bell | [[f10-notify]] |

Questions and answers: [[viva-f2]]

## 6 · Workspace Management and Google Drive Integration

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **6.1** | connects Google Drive and uses a folder as a workspace | `drive_auth_url`, `drive_connect`, `create_workspace` in `routers/drive_workspaces.py`; `drive.py`; `drive/FolderPicker.jsx` | [[f6-rename]], [[f6-description]], [[f6-limit]] |
| **6.2** | shows the files and marks script and config | `get_workspace`, `mark_files`; `Files` in `drive/Workspaces.jsx` | [[f6-search]], [[f6-types]], [[f6-preview]] |
| **6.3** | copies the files to the job's folder on the host | `agent_files`, `agent_file`; `_stage` in `agent/agent.py`; the folder itself is F3 (Mehedi) | [[f6-ignore]] |
| **6.4** | saves checkpoints and outputs in Drive, to view and download | `_save_output`, `workspace_results`, `download_output`; `Results` in `Workspaces.jsx`; table `job_outputs` | [[f6-results-filter]], [[f6-zip]] |

Questions and answers: [[viva-f6]]

## 10 · Reliability Monitoring and Session Recovery

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **10.1** | notices when a node misses several reports | `mark_offline` in `node_health.py`; `CONTACT_TIMEOUT` in `job_execution.py` | [[f10-timing]], [[f10-notify]] |
| **10.2** | interrupts the job, stops billing, refunds | `settle` in `billing.py` calls `interrupt_rental` in `job_execution.py` | [[f10-notify]], [[f10-history]] |
| **10.3** | finds the latest checkpoint and offers another node | `_checkpoint`, `recovery`, `resume` in `routers/jobs.py`; `Recovery` in `jobs/JobDetail.jsx` | [[f10-choose-checkpoint]], [[f10-max-resume]] |
| **10.4** | records the result and cleans the disconnected host | table `job_recoveries`; `agent/recovery.py` keeps one checkpoint until it is uploaded, then deletes it | [[f10-history]] |
| **10.5** | calculates the host's reliability score | `sessions_count`, `interrupted_count` in `nodes`; `_host_reputation` in `routers/nodes.py`; `Reputation` in `marketplace/Marketplace.jsx` | [[f10-filter]], [[f10-label]], [[f10-min-sessions]], [[f10-node-sessions]] |

Questions and answers: [[viva-f10]]

## 12 · Compute Node Hardware Verification and Resource Validation

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **12.1** | gives the worker as a ZIP with instructions | `worker_agent` in `routers/nodes.py`; `marketplace/WorkerSetup.jsx`; `agent/CONNECT.md` | [[f12-start-file]], [[f1-new-key]] |
| **12.2** | detects GPU, VRAM, CPU, cores, RAM, disk, Python | `inventory`, `disk` in `agent/hardware.py`; GPU in `agent/metrics.py` | [[f12-os]] |
| **12.3** | compares detected and registered values | `verify_report`, `_matches`, `_model` in `verification.py` | [[f1-verify-rules]], [[f12-os]], [[f12-min-hardware]] |
| **12.4** | sets pending, verified or mismatch, never from simulated values | `verify_report`, `_record` | [[f12-summary]] |
| **12.5** | shows both side by side, allows correction and a new check | `Comparison` in `marketplace/HardwareVerification.jsx`; `reverify` | [[f12-difference]], [[f12-verify-all]], [[f1-verify-cooldown]] |
| **12.6** | blocks rentals of nodes that are not verified, shows a badge | `require_available` in `billing.py`; `VerificationBadge` in `core/ui.jsx` | [[f1-filter-verified]] |
| **12.7** | checks again after changes | `request_check` in `update_node`; each report runs `verify_report` | [[f12-verify-all]] |
| **12.8** | keeps a history | table `node_verifications`; `verification` in `routers/nodes.py` | [[f12-history-filter]] |

Questions and answers: [[viva-f12]]

## The other features

| SRS | Feature | Member |
|---|---|---|
| 1, 4, 8, 9 | Marketplace, AI estimate, job submission, training studio | Shakibul (23301399) |
| 3, 5, 7, 11 | Workspace isolation, worker and telemetry, wallet and billing, rentals | Mehedi (23301352) |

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
| filter, search, only show | [[f6-search]], [[f6-results-filter]], [[f10-filter]], [[f12-history-filter]], [[f1-filter-ram]] |
| sort, order, priority | [[q-sort]], [[q-drag]], [[q-move-top]], [[q-priority]], [[f1-sort]] |
| pages, limit | [[f1-pagination]] |
| add a field, store, save | [[f6-description]], [[f12-os]], [[q-start-later]], [[f1-field-column]] |
| new table | [[f1-field-table]], [[f1-favourites]], [[g-crud]] |
| count, average, total, statistics | [[q-stats]], [[f12-summary]], [[f10-node-sessions]] |
| chart, graph | [[g-bar-chart]] |
| edit, rename | [[f6-rename]], [[f8-rename]] |
| delete, clear | [[q-clear]], [[f8-delete-finished]] |
| limit, rule, not allowed, validate | [[f8-limit-queue]], [[f6-limit]], [[f10-max-resume]], [[f12-min-hardware]], [[f1-rule-ram-vram]] |
| change a formula or score | [[f10-min-sessions]], [[f1-verify-rules]] |
| history, log | [[f10-history]], [[f12-history-filter]] |
| later, after some time | [[q-start-later]], [[f10-timing]] |
| only admin, role | [[g-admin-page]] |
| export, download | [[f6-zip]], [[f8-csv]], [[f12-start-file]] |
| warning, notification | [[f10-notify]], [[f12-summary]] |
| new page, new tab | [[f10-history]], [[g-page]] |
| something the worker program does | [[f12-os]] |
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
python ..\JUNU-docs\templates\demo_data.py --fresh --live
```

**Wait until it says that the practice data is ready.** Then start the backend in Terminal 1. It needs the same variables:

```powershell
cd G:\Tensorgrid\backend
$env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
python -m uvicorn practice_drive:app --app-dir ..\JUNU-docs\templates --reload --port 8000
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
- [ ] Do at least these five recipes by hand: [[q-move-top]], [[f6-search]], [[f6-rename]], [[f10-label]], [[g-crud]]. Undo them afterwards ([[undo]]).
- [ ] Read the Viva pages once.

**Just before**

- [ ] `git switch JUNU-docs` and `git status` (no surprise changes).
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
| check my branch | `git branch --show-current` (it should say `JUNU-docs`) |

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

%%page features | My features: files, API and tables | Map | which features are mine; which file feature list f2 f6 f10 f12 owner who made my work
| Feature | Backend | Frontend | Main tables |
|---|---|---|---|
| **F2** Training Job Queue | `job_queue.py`, `/jobs/queues` routes in `routers/jobs.py` | `features/jobs/JobQueue.jsx` | `rental_queues`, `job_queue_entries` |
| **F6** Google Drive Workspaces | `routers/drive_workspaces.py`, `drive.py` | `features/drive/` Workspaces, FolderPicker, DriveCallback | `drive_connections`, `workspaces`, `job_outputs` |
| **F10** Reliability and Recovery | `node_health.py`, `job_execution.py`, `/recovery` and `/resume` in `routers/jobs.py` | `Recovery` in `features/jobs/JobDetail.jsx`, `Reputation` in `features/marketplace/Marketplace.jsx` | `job_recoveries`, `job_runs`, `nodes` |
| **F12** Hardware Verification | `verification.py`, `/verification` routes in `routers/nodes.py` | `features/marketplace/` HardwareVerification, WorkerSetup | `node_verifications` |

Backend paths start with `backend/`, frontend paths with `frontend/src/`.

## My parts of the worker program (`agent/`)

It runs on the host's PC, not on the server. The rest of it belongs to Mehedi (SRS 5 and 3) and Shakibul (SRS 8).

| File | What it does |
|---|---|
| `agent/hardware.py` | finds CPU, cores, Python versions and free disk (F12) |
| `agent/recovery.py` | saves the newest checkpoint after a disconnect (F10) |
| `agent/CONNECT.md` | the instructions in the ZIP (F12) |
| `agent/agent.py` | `_stage` copies the Drive files, `sync_checkpoints` uploads them (F6) |

After a change in `agent/`, restart the worker. The backend's `--reload` does not restart it.

## Made by my team members

The numbers are from the SRS. If a question is about one of these, say so. My features only use them.

- **Shakibul (Member 1)**: 1 marketplace and nodes, 4 AI estimate, 8 job submission, 9 training studio.
- **Mehedi (Member 2)**: 3 workspace isolation, 5 worker agent and telemetry, 7 wallet and billing, 11 rentals and pricing.

Two things can confuse a reader of the code:

- **Git history:** many commits in the queue and the hardware verification files are from Shakibul. The SRS gives both features to me, so I must be able to explain them.
- **Old numbers:** some comments still use our first feature list, where F2 was accounts and roles and F12 was administration. In the SRS, sign-in, accounts and admin pages are not separate features.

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
| Job queue (`/jobs/queue`) | `jobs/JobQueue.jsx` | `GET /jobs/queues/1` |
| · settings (failure, minimum time) | `QueuePanel` in JobQueue | `PATCH /jobs/queues/1` |
| · arrow buttons | `Move` in JobQueue | `PUT /jobs/queues/1/order` |
| Workspaces (`/workspaces`) | `drive/Workspaces.jsx` | `GET /drive/status`, `GET /workspaces` |
| · connect box | `ConnectDrive` in Workspaces | `GET /drive/auth-url` |
| · file table, Script and Config buttons | `Files` in Workspaces | `PUT /workspaces/1/marks` |
| · checkpoints and outputs | `Results` in Workspaces | `GET /workspaces/1/results` |
| · folder popup | `drive/FolderPicker.jsx` | `GET /drive/folders` |
| Return from Google (`/drive/callback`) | `drive/DriveCallback.jsx` | `POST /drive/connect` |
| Session recovery box on an interrupted job (`/jobs/9`) | `Recovery` in `jobs/JobDetail.jsx` | `GET /jobs/9/recovery` |
| Reliability text on a GPU card | `Reputation` in `marketplace/Marketplace.jsx` | `GET /nodes` |
| Hardware verification (`/host/nodes/1/verification`) | `marketplace/HardwareVerification.jsx` | `GET /nodes/1/verification` |
| · registered and detected table | `Comparison` in HardwareVerification | |
| · worker setup, ZIP button | `marketplace/WorkerSetup.jsx` | `GET /nodes/worker-agent.zip` |
| Verified badge | `VerificationBadge` in `core/ui.jsx` | |
| Marketplace, My Nodes, jobs, studio (Shakibul) | `marketplace/`, `jobs/` | `GET /nodes`, `GET /jobs` |
| Wallet, rentals, telemetry (Mehedi) | `wallet/`, `rentals/`, `telemetry/` | |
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

## F2 · queue routes in `backend/routers/jobs.py`

| Method and path | What it does |
|---|---|
| `GET /jobs/queues/{rental_id}` | running job, waiting jobs and settings |
| `PATCH /jobs/queues/{rental_id}` | pause, pause after a failure, minimum time |
| `PUT /jobs/queues/{rental_id}/order` | new order; needs `expected_order` and `job_ids` |
| `DELETE /jobs/queues/{rental_id}/jobs/{job_id}` | remove a waiting job |

Jobs enter the queue with `POST /jobs` or `POST /jobs/{id}/launch`. The worker takes them with `GET /agent/jobs/next`.

## F6 · `backend/routers/drive_workspaces.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /drive/status` | signed in | is my Drive connected? |
| `GET /drive/auth-url` | signed in | address of Google's permission page |
| `POST /drive/connect` | signed in | finish with Google's code |
| `DELETE /drive/connection` | signed in | disconnect |
| `GET /drive/folders?parent=root` | signed in | folders for the picker |
| `GET /workspaces`, `POST /workspaces` | owner | list, add |
| `GET /workspaces/{id}` | owner | files of the folder |
| `PUT /workspaces/{id}/marks` | owner | mark script and config |
| `DELETE /workspaces/{id}` | owner | stop using the folder |
| `GET /workspaces/{id}/results` | owner | saved checkpoints and outputs |
| `GET /workspaces/results/{id}/download` | owner | download one file |
| `GET /agent/jobs/{id}/files` | worker | files to copy, each with a signature |
| `GET /agent/jobs/{id}/files/{file_id}` | worker | download one of them |
| `POST /agent/jobs/{id}/outputs` | worker | upload a result file |

"Worker" means: the header `X-Agent-Key` with the node's key, no user.

## F10 · recovery routes in `backend/routers/jobs.py`

| Method and path | What it does |
|---|---|
| `GET /jobs/{id}/recovery` | latest checkpoint and possible rentals, or the replacement job |
| `POST /jobs/{id}/resume?rental_id=1&checkpoint_id=4` | create the replacement job |

The reliability score has no route of its own. It is part of `GET /nodes`.

## F12 · verification routes in `backend/routers/nodes.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /nodes/{id}/verification` | owner | registered and detected values, history |
| `POST /nodes/{id}/verification` | owner | ask for a new check |
| `GET /nodes/worker-agent.zip` | host | download the worker |

The detected values arrive with each report at `POST /agent/heartbeat`.

%%page tables | Database tables and columns | Map | database schema table column models erd foreign key relation primary key
All tables are classes in `backend/models.py`. These are the ones my features use.

%%TABLES%%

## Relations in simple words

- One **rental** has one **rental_queues** row with settings (only when something was changed) and many **jobs**.
- One waiting **job** has one **job_queue_entries** row. The lowest `sort_rank` starts first.
- One **user** has one **drive_connections** row and many **workspaces**.
- One **job** has many **job_outputs**. The file is in Google Drive, the table only keeps its Drive id.
- One **job_recoveries** row connects the interrupted job, the checkpoint and the replacement job.
- One **node** has many **node_verifications**, but only one with `current = true`.

Create a new table: [[g-crud]]. Add a column: [[f1-field-column]]. Look at the data: [[sql]].

%%page sql | See and change data with SQL | Map | sql query select join group by update delete drop table show data database viewer alter
`sql.py` uses the same database as the terminal it runs in, and only reads unless you add `--write`. It hides keys and tokens.

```powershell
cd G:\Tensorgrid\backend
python ..\JUNU-docs\templates\sql.py tables
python ..\JUNU-docs\templates\sql.py columns nodes
python ..\JUNU-docs\templates\sql.py "SELECT id, gpu_model, hourly_rate FROM nodes WHERE vram_gb >= 16 ORDER BY hourly_rate"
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
python -m pytest tests/test_job_queue.py -q
```

My test files: `test_job_queue.py`, `test_f6_drive_workspaces.py`, `test_node_verification.py`. Recovery is tested in `test_f8_jobs.py` and `test_f7_billing.py`. The worker's tests are in `agent/`: run `python -m pytest -q` there.

## Write a test

Add this at the end of `backend/tests/test_job_queue.py`:

```python
def test_paused_queue_gives_no_job(client, queue):
    user, _, agent, _, path, submit, _ = queue
    submit("first")
    client.patch(path, headers=user, json={"paused": True})
    assert claim(client, agent) is None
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

**The SRS says SSLCommerz. Why do I see shurjoPay?**
The wallet uses the shurjoPay Sandbox in the code. Payments are Mehedi's feature (SRS 7), so Mehedi can explain that choice. Both are test payments with no real money.

**How did three people work together?**
Each feature has its own router and its own frontend folder. `registry.js` finds the folders automatically, so we rarely edit the same file.

%%page viva-f2 | Viva: F2 Training Job Queue | Viva | viva f2 queue fifo order pause resume priority sort_rank question explain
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

%%page viva-f6 | Viva: F6 Google Drive Workspaces | Viva | viva f6 google drive oauth refresh token workspace scope signature upload question explain
**What is a workspace?**
One folder in the researcher's Google Drive. We save its Drive id and the marked script and config, not the files.

**How does the connection work?**
OAuth 2.0 with an authorization code. The page sends the user to Google. Google returns a code. The server exchanges the code for tokens. The user's Google password never reaches us.

**What is `state` for?**
A random text that the browser keeps and compares after the return. It stops another site from connecting a foreign account (CSRF).

**Which tokens are there?**
An access token works for about one hour and stays in the server's memory. The refresh token gets new access tokens. Only the refresh token is saved, and it is encrypted (Fernet, `encrypt` in `drive.py`).

**Which rights do you ask for?**
Read access to Drive files, to read the chosen folder, and `drive.file`, which lets the app write only files that it created.

**Does the host get the Google token?**
Never. The worker asks our server, and the server reads from Drive and passes the bytes on.

**Why is there a signature on each file?**
The worker gets a list of files with an HMAC signature for this job, node and file. With another file id, the signature is wrong and the answer is 403. So a worker cannot read the rest of the Drive.

**Where are the results saved?**
In the researcher's Drive under "TensorGrid results / workspace / job-5 name". The table `job_outputs` keeps the Drive id, size and type.

**What happens to the files on the host?**
They are copied into the job's folder, and the folder is deleted when the job ends (F3, Mehedi).

**What if the user removes our access at Google?**
The next call fails, the connection gets the status `expired`, and the page asks to connect again (`_drive_errors`).

**Is there a limit?**
1,000 files and 6 folder levels. Google Docs and Sheets are not copied, because they have no normal file content.

%%page viva-f10 | Viva: F10 Reliability and Recovery | Viva | viva f10 recovery checkpoint resume interrupted reliability score missed reports refund question explain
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
Each interruption counts the same, also a short power cut. [[f10-min-sessions]] shows a first improvement.

%%page viva-f12 | Viva: F12 Hardware Verification | Viva | viva f12 how does hardware verification work verified mismatch pending badge zip question explain
**How does hardware verification work?**
The worker reports the real GPU, memory, CPU, Python versions and free disk. `verify_report` compares them with the host's form. The result is `pending`, `verified` or `mismatch`, with a list of wrong fields.

**What does it block?**
A new rental needs a verified node (`require_available`). The marketplace shows a badge. A rental that is already active continues.

**How do you find the hardware?**
GPU name and VRAM from `nvidia-smi`, RAM and cores from `psutil`, the CPU name from the operating system, and the Python versions by starting each installed Python once.

**Why not compare the GPU names directly?**
The driver says "NVIDIA GeForce RTX 4090", the host writes "RTX 4090". `_model` removes the brand, symbols and spaces. It keeps endings such as Ti and SUPER, because those are different cards.

**Must memory match exactly?**
No. Drivers and the system reserve some of it, so a difference of 0.5 GiB or 2% is allowed. Free disk must be at least the promised amount.

**What about simulated values?**
They never verify a node. The result stays `pending` with the reason "simulated".

**What if the host edits the hardware later?**
`update_node` compares the values before and after. If they changed, the node goes back to `pending` until the next real report.

**And if the PC changes?**
Each report is checked, so a different card is found within seconds.

**Is a history row saved every 10 seconds?**
No. `_record` saves a new row only when the result, the reason or the hardware changes.

**Is the node's key in the ZIP?**
No. The ZIP is the same for every host. The worker asks for the key at the start.

**Can a host cheat the verification?**
Partly. The host controls the PC and could change the worker. It finds mistakes and simple lies, not a skilled attacker. We could add a small benchmark job as a second proof.

%%page not-built | Limits of my features, and likely questions | Viva | missing not implemented gap limits likely question honest
Everything in SRS 2, 6, 10 and 12 has its place in the code ([[srs]]). These limits are good questions for a teacher.

| Point | Now | What to say or do |
|---|---|---|
| 10.3 which checkpoint | always the newest usable one | [[f10-choose-checkpoint]] |
| 10.3 continuing | depends on the user's script | say it: the SRS has this note too |
| 10.4 result of a recovery | saved, but there is no overview page | [[f10-history]] |
| 10.2 message | the status changes, but the bell says nothing about the interruption | [[f10-notify]] |
| 2.3 reordering | arrow buttons only | [[q-drag]] |
| 6.2 viewing files | names only, no content | [[f6-preview]] |
| 12 honesty of the host | a changed worker could send false values | [[viva-f12]] has an answer |

Practise two or three of them until you can do them without reading every line.
