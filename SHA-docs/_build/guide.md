%%page start | Start here | Start | begin how to use help method any question
This guide covers the features made by **Md. Shakibul Islam (23301399)**: Marketplace and Nodes (F1), AI Resource Estimation (F4), Job Submission (F8) and Training Studio (F9). These are features 1, 4, 8 and 9 in the SRS: [[srs]].

It also covers the Job Queue and Hardware Verification. The SRS gives those two to Junaed, but they work closely with my features.

## How to use it in the test

1. Type words from the question in the search box, for example `filter ram`, `new column`, `chart`, `delete button`.
2. Open a **recipe** (a tested change). Each one shows the file, the code to **find**, and the code to **paste**.
3. If no recipe fits exactly, open the closest one and change the names. [[method]] shows how to do that for any question.

Each recipe was applied alone to a clean copy of the project on 1 January 2027 and checked with automatic tests, in the browser, or both. Two recipes together were not tested.

## What to open first

| You need to… | Open |
|---|---|
| start the project | [[run]] |
| find a requirement such as 8.3 | [[srs]] |
| know which file to change | [[screen]] and [[features]] |
| build something completely new | [[g-crud]] |
| add one field to the GPU or job form | [[f1-field-column]], [[f8-form-field]] |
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

%%page srs | My SRS requirements, point by point | Start | srs requirement functional point number where is it in the code 23301399 feature 1 4 8 9 proof traceability
The SRS gives me (23301399) four features: **1, 4, 8 and 9**. Each point below has its place in the code and the recipes that change it.

Backend paths start with `backend/`, frontend paths with `frontend/src/features/`.

## 1 · GPU Marketplace and Compute Node Management

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **1.1** | lets a host register and update a node | `register_node`, `update_node` in `routers/nodes.py`; form `marketplace/NodeForm.jsx`; table `nodes` | [[f1-field-column]], [[f1-field-table]], [[f1-bulk-price]] |
| **1.2** | checks the details; only the owner edits or removes | rules: `NodeCreate`, `NodeUpdate` in `schemas.py` and `validate` in `NodeForm.jsx`; owner: `node.host_id != host.id` gives 403 in `update_node`, `delete_node` | [[f1-change-limits]], [[f1-rule-ram-vram]], [[f1-max-nodes]] |
| **1.3** | gives each node an API key and a status | `agent_api_key` in `register_node`, shown by `AgentKey` in `marketplace/MyNodes.jsx`; column `nodes.status` (available is stored as `online`), changed by the worker's reports | [[f1-new-key]], [[f1-pause-button]] |
| **1.4** | shows nodes, price, host reputation and a detail page | `list_nodes`, `get_node`, `_host_reputation`; `marketplace/Marketplace.jsx` (`GpuCard`, `Reputation`), `marketplace/NodeDetail.jsx` | [[f1-card-info]], [[f1-compare]], [[f1-reviews]], [[f1-similar]] |
| **1.5** | filters by VRAM and price, sorts by price or VRAM | `min_vram`, `max_price`, `SORTS` in `list_nodes`; the filter panel in `Marketplace.jsx` | [[f1-filter-ram]], [[f1-filter-min-price]], [[f1-sort]] |

Questions and answers: [[viva-f1]]

## 4 · AI Based Resource Estimation

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **4.1** | takes model details and batch size, and checks them | `EstimateRequest` in `schemas.py`; `check` in `marketplace/EstimateResources.jsx` | [[f4-new-input]], [[f4-preset]] |
| **4.2** | estimates VRAM and RAM with Gemini, as advice only | `ask_gemini`, `parse_estimate` in `routers/estimate.py`; the "Advisory estimate" badge in `Result` | [[f4-headroom]], [[f4-matching]], [[f4-history]] |
| **4.3** | says clearly when there is no estimate, and shows no numbers | `EstimateUnavailable` in `routers/estimate.py`: 429 quota used up, 503 not reachable, 502 unusable answer | [[f4-rate-limit]] |

Questions and answers: [[viva-f4]]

## 8 · Job Submission and Training Execution

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **8.1** | lets me choose one of my active rentals | `GET /jobs/rentals` (`job_rentals`) in `routers/jobs.py`; the rental list in `jobs/NewJob.jsx` | [[f8-form-field]] |
| **8.2** | takes the run specification | `JobCreate` in `schemas.py`; `RunForm` in `NewJob.jsx`; table `jobs` | [[f8-form-field]], [[g-form-kit]] |
| **8.3** | checks it, and that the rental has time left | `_validate` in `routers/jobs.py`; `validate_spec`, `time_left` in `job_execution.py` | [[f8-unique-name]], [[f8-limit-queue]] |
| **8.4** | queues the job, gives it to the worker, tracks the status | `create_job` and `launch_job`; the worker asks `next_job` in `routers/telemetry.py`; `finish` in `job_execution.py` | [[f8-summary]], [[f8-sort-date]], [[g-badge]] |
| **8.5** | prepares Python, installs dependencies, runs, saves logs and files | the worker program: `prepare` and `supervise` in `agent/execution.py`, `_execute` and `upload_results` in `agent/agent.py` | none, explain it with [[flow]] |
| **8.6** | stops a job on request or when the rental ends, and saves files first | `stop_job`; `control` in `routers/telemetry.py` tells the worker to stop; `_execute` uploads the files before it reports the end | [[f8-max-runtime]] |

Questions and answers: [[viva-f8]]

## 9 · Active Training Studio and Results Management

| Point | The system… | Where in the code | Recipes near it |
|---|---|---|---|
| **9.1** | shows live output and errors, status, time left and cost | `jobs/Terminal.jsx`, `job_logs`; `RentalSummary` in `jobs/StudioPanels.jsx`; `snapshot` and `_billing` in `training_studio.py` | [[f9-stream-filter]], [[f9-errors]], [[f9-progress]], [[f9-time-warning]] |
| **9.2** | shows GPU, VRAM, CPU, RAM and temperature, and labels simulated values | `Telemetry` in `StudioPanels.jsx` (badge "Simulated"); `snapshot` reads `node_telemetry` | [[f9-telemetry-chart]], [[f9-temp-warning]] |
| **9.3** | shows metrics only when the script prints them | `measurements` in `jobs/transcript.js`; no match means no metrics | [[f9-loss-chart]] |
| **9.4** | lets me stop the job or extend the rental here | `act` in `jobs/JobDetail.jsx`; it calls `POST /jobs/{id}/stop` or `POST /rentals/{id}/extend` | [[f9-time-warning]], [[f8-max-runtime]] |
| **9.5** | lists output files and checkpoints and saves them to Drive | `Results` in `StudioPanels.jsx`; table `job_outputs`; the worker uploads the files | [[f9-file-size]] |
| **9.6** | keeps a history that I can open again | `jobs/MyJobs.jsx`, `list_jobs`; a finished job opens the same page `/jobs/1` with its logs and files | [[f8-sort-date]], [[f8-csv]], [[f8-rerun]] |

Questions and answers: [[viva-f9]]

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
| filter, search, only show | [[f1-filter-ram]], [[f1-filter-python]], [[f1-filter-verified]], [[f1-search-more]] |
| sort, order | [[f1-sort]], [[f8-sort-date]], [[q-sort]] |
| pages, limit | [[f1-pagination]], [[f1-api-paging]] |
| add a field, store, save | [[f1-field-column]], [[f1-field-table]], [[f8-form-field]], [[f8-notes]] |
| like, bookmark, rate | [[f1-favourites]], [[f1-reviews]] |
| count, average, total, statistics | [[f1-stats]], [[f8-summary]] |
| chart, graph | [[f9-loss-chart]], [[g-bar-chart]], [[f9-telemetry-chart]] |
| edit, rename | [[f8-rename]] |
| delete | [[f8-delete-finished]], [[f8-delete-drafts]], [[q-clear]] |
| limit, rule, not allowed, validate | [[f1-rule-ram-vram]], [[f1-change-limits]], [[f1-max-nodes]], [[f8-unique-name]], [[f8-limit-queue]] |
| only admin, role | [[g-admin-page]] |
| export, download | [[f8-csv]] |
| warning, notification | [[f9-temp-warning]], [[f9-time-warning]], [[f9-notify]] |
| new page, new tab | [[g-page]] |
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
| Safe to break | **no** | yes, delete the file and start again |

The commands above use the **hosted** database. You do not need to change anything.

## Practice database

Use this to rehearse, to show running jobs without a GPU, or when there is no internet. In Terminal 1:

```powershell
cd G:\Tensorgrid\backend
$env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
python ..\SHA-docs\templates\demo_data.py
python -m uvicorn main:app --reload --port 8000
```

Terminal 3 keeps the GPUs online and one job training. It needs the same variables:

```powershell
cd G:\Tensorgrid\backend
$env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
python ..\SHA-docs\templates\demo_data.py --live
```

The variables only work in that terminal. **Close the terminal and open a new one to go back to the hosted database.**

To start again with fresh practice data, stop the backend and run `Remove-Item G:\Tensorgrid\backend\practice.db`.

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
- [ ] Do at least these five recipes by hand: [[f1-filter-ram]], [[f1-field-column]], [[f8-rename]], [[f9-loss-chart]], [[g-crud]]. Undo them afterwards ([[undo]]).
- [ ] Read the Viva pages once.

**Just before**

- [ ] `git switch SHA-docs` and `git status` (no surprise changes).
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
| check my branch | `git branch --show-current` (it should say `SHA-docs`) |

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

%%page features | My features: files, API and tables | Map | which file feature list f1 f4 f8 f9 queue owner who made my work
| Feature | Backend | Frontend | Main tables |
|---|---|---|---|
| **F1** Marketplace and Nodes | `routers/nodes.py` | `features/marketplace/` Marketplace, NodeDetail, MyNodes, NodeForm | `nodes`, `node_training_disks`, `node_booking_policies` |
| **F4** AI Resource Estimation | `routers/estimate.py` | `features/marketplace/EstimateResources.jsx` | none |
| **F8** Job Submission | `routers/jobs.py`, `job_execution.py` | `features/jobs/` MyJobs, NewJob, JobDetail | `jobs`, `job_runs` |
| **F9** Training Studio | `training_studio.py`, routes in `routers/jobs.py` | `features/jobs/` JobDetail, StudioPanels, Terminal, `transcript.js` | `job_logs`, `job_outputs`, `node_telemetry` |

Backend paths start with `backend/`, frontend paths with `frontend/src/`.

## Made by my team members

The numbers are from the SRS. If a question is about one of these, say so. My features only use them.

- **Mehedi (Member 2)**: 3 workspace isolation, 5 worker agent and telemetry, 7 wallet and billing, 11 rentals and pricing. The endpoints that the worker calls to fetch and finish jobs (`/agent/jobs/…`) are in Mehedi's `routers/telemetry.py`.
- **Junaed (Member 3)**: 2 training job queue, 6 Google Drive workspaces, 10 reliability and recovery, 12 hardware verification.

Two of Junaed's features are close to mine, so this guide has recipes for them too:

| Feature | Backend | Frontend | Main tables |
|---|---|---|---|
| **2** Training Job Queue | `job_queue.py`, `/jobs/queues` routes in `routers/jobs.py` | `features/jobs/JobQueue.jsx` | `rental_queues`, `job_queue_entries` |
| **12** Hardware Verification | `verification.py`, `/verification` routes in `routers/nodes.py` | `features/marketplace/` HardwareVerification, WorkerSetup | `node_verifications` |

Git shows my commits in these files too.

**Old numbers in the code:** some comments still use our first feature list, where F2 was accounts and roles and F12 was administration. In the SRS, sign-in, accounts and admin pages are not separate features.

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
| Marketplace (`/marketplace`) | `marketplace/Marketplace.jsx` | `GET /nodes` |
| · filters on the left | the `<aside>` in Marketplace | |
| · one GPU card | `GpuCard` in Marketplace | |
| · Estimate resources popup | `marketplace/EstimateResources.jsx` | `POST /estimate` |
| One GPU (`/marketplace/1`) | `marketplace/NodeDetail.jsx` | `GET /nodes/1` |
| · price and rent box | NodeDetail; booking itself is `rentals/Booking.jsx` (Mehedi) | |
| My Nodes (`/host/nodes`) | `marketplace/MyNodes.jsx` | `GET /nodes/mine` |
| Register / Edit node | `marketplace/NodeForm.jsx` | `POST /nodes`, `PUT /nodes/1` |
| Hardware check (Junaed) | `marketplace/HardwareVerification.jsx` | `GET /nodes/1/verification` |
| My Jobs (`/jobs`) | `jobs/MyJobs.jsx` | `GET /jobs` |
| New job (`/jobs/new`) | `jobs/NewJob.jsx` | `GET /jobs/rentals`, `POST /jobs` |
| Job queue (`/jobs/queue`, Junaed) | `jobs/JobQueue.jsx` | `GET /jobs/queues/1` |
| Training studio, results, draft (`/jobs/1`) | `jobs/JobDetail.jsx` | `GET /jobs/1/studio` |
| · four number cards, telemetry, saved files | `jobs/StudioPanels.jsx` (`RentalSummary`, `Telemetry`, `Results`) | |
| · live terminal | `jobs/Terminal.jsx` | `GET /jobs/1/logs` |
| · latest metrics under the terminal | `Terminal.jsx`, found by `jobs/transcript.js` | |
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

## F1 · `backend/routers/nodes.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /nodes` | signed in | marketplace; filters `min_vram, max_price, q, online_only, sort` |
| `GET /nodes/{id}` | signed in | one GPU |
| `GET /nodes/mine` | host | my GPUs with worker keys |
| `POST /nodes` | host | register a GPU, creates the key |
| `PUT /nodes/{id}` | owner | change some fields |
| `DELETE /nodes/{id}` | owner | remove; 409 while rented |
| `GET /nodes/{id}/verification` | owner | hardware check and history (Junaed, SRS 12) |
| `POST /nodes/{id}/verification` | owner | ask for a new check (Junaed, SRS 12) |
| `GET /nodes/worker-agent.zip` | host | download the worker program (Junaed, SRS 12) |

## F4 · `backend/routers/estimate.py`

| Method and path | Who | What it does |
|---|---|---|
| `POST /estimate` | signed in | asks Gemini for VRAM and RAM |

## F8, F9 and Junaed's Queue · `backend/routers/jobs.py`

| Method and path | What it does |
|---|---|
| `GET /jobs?status=running` | my jobs |
| `GET /jobs/rentals` | my active rentals, for the New job form |
| `POST /jobs` | create; `as_draft: true` only saves it |
| `GET /jobs/{id}` | one job |
| `POST /jobs/{id}/launch` | draft → queued |
| `POST /jobs/{id}/stop` | cancel or stop |
| `DELETE /jobs/{id}` | delete a draft or waiting job |
| `GET /jobs/{id}/studio` | F9: job, rental, cost, telemetry, files |
| `GET /jobs/{id}/logs?after=0` | F9: next log pieces after a number |
| `GET /jobs/{id}/recovery`, `POST /jobs/{id}/resume` | continue from a checkpoint (recovery, F10) |
| `GET /jobs/queues/{rental_id}` | Queue: running and waiting jobs |
| `PATCH /jobs/queues/{rental_id}` | Queue: pause, pause on failure, minimum time |
| `PUT /jobs/queues/{rental_id}/order` | Queue: new order |
| `DELETE /jobs/queues/{rental_id}/jobs/{job_id}` | Queue: remove a waiting job |

Every job endpoint needs the researcher role and only shows the user's own jobs.

%%page tables | Database tables and columns | Map | database schema table column models erd foreign key relation primary key
All tables are classes in `backend/models.py`. These are the ones my features use.

%%TABLES%%

## Relations in simple words

- One **user** (host) has many **nodes**. `nodes.host_id → users.id`
- One **node** has many **rentals**. `rentals.node_id → nodes.id`
- One **rental** has many **jobs**. `jobs.rental_id → rentals.id`
- One **job** has many **log** pieces and **output** files, but one **run** and one **queue entry**.
- A node has one current verification and many old ones.

Create a new table: [[g-crud]]. Add a column: [[f1-field-column]]. Look at the data: [[sql]].

%%page sql | See and change data with SQL | Map | sql query select join group by update delete drop table show data database viewer alter
`sql.py` uses the same database as the terminal it runs in, and only reads unless you add `--write`. It hides keys and tokens.

```powershell
cd G:\Tensorgrid\backend
python ..\SHA-docs\templates\sql.py tables
python ..\SHA-docs\templates\sql.py columns nodes
python ..\SHA-docs\templates\sql.py "SELECT id, gpu_model, hourly_rate FROM nodes WHERE vram_gb >= 16 ORDER BY hourly_rate"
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
python -m pytest tests/test_f1_nodes.py -q
```

My test files: `test_f1_nodes.py`, `test_f4_estimate.py`, `test_f8_jobs.py`, `test_f9_studio.py`. For the queue and the hardware check (Junaed): `test_job_queue.py`, `test_node_verification.py`.

## Write a test

Add this at the end of `backend/tests/test_f1_nodes.py`:

```python
def test_cheap_nodes(client, two_hosts):
    client.post("/nodes", json=NODE, headers=two_hosts["a"])
    answer = client.get("/nodes?max_price=100", headers=two_hosts["r"])
    assert answer.status_code == 200
    assert len(answer.json()) == 1
```

%%page no-gpu | Show jobs and GPUs without a real GPU | Learn | demo no gpu offline simulate worker telemetry running job practice live
- With the **practice database** and `demo_data.py --live` you have 8 GPUs, one active rental, a queue with 3 jobs, and the job `live-resnet-demo`, which prints a new loss every 5 seconds. See [[run]].
- With the **hosted database** the GPUs are online only while a host's worker runs on a PC with an NVIDIA GPU.
- The **New job** form reads files from Google Drive. The practice data has no Drive connection, so the form shows an error instead of files. For a full run use the hosted database with your own Google account, a workspace and an active rental.
- In practice mode, buttons that need a worker behave like this: **Stop job** works for `live-resnet-demo` after about 5 seconds, and waiting jobs never start.
- **AI estimates** need internet and the Gemini key in `.env`. Without them use [[f4-fallback]].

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

%%page viva-f1 | Viva: F1 Marketplace and Nodes | Viva | viva f1 node marketplace reliability filter key question explain
**Show the path of a filter.**
Typing changes the state `f` in `Marketplace.jsx` → a new address `/nodes?min_vram=16` → `list_nodes` in `nodes.py` adds `.filter(Node.vram_gb >= min_vram)` → the JSON list is drawn as cards.

**How is reliability calculated?**
`100 × (sessions − interrupted) / sessions` over all nodes of one host (`_host_reputation`). Without sessions it is `None`, shown as "New host".

**Why is a new node offline?**
It becomes online after the first report from the worker program on that PC.

**What is the agent key for?**
It identifies the node. The worker sends it in `X-Agent-Key`. Only the owner sees it, because `NodePublic` has no key field and `NodeOwner` has.

**What happens when a node is deleted?**
With requested or active rentals: 409. With history: the row stays with status `removed` and the key is deleted, because old bills point to it (soft delete). Otherwise the row is deleted.

**Why is the training folder in another table?**
`create_all` does not change old tables. A separate one-to-one table needed no migration on the shared database.

%%page viva-f4 | Viva: F4 AI Resource Estimation | Viva | viva f4 gemini ai estimate vram prompt question explain
**What does it do?**
The researcher describes a model. Gemini estimates the VRAM and RAM for one GPU. A button then sets the Min VRAM filter.

**Why does the backend call Gemini and not the browser?**
The API key must stay secret. Everything in the browser is visible to the user.

**How do you get numbers and not a text?**
The instructions describe an exact JSON shape, and `responseMimeType: application/json` asks Gemini for JSON.

**Do you trust the answer?**
No. `parse_estimate` checks that the values are numbers, in a possible range, and that the parts are not much larger than the total. Otherwise the user gets an error and no numbers.

**What if Gemini is down?**
`EstimateUnavailable` carries a clear message: 503 when it cannot be reached, 429 when the quota is used up, 502 for an unusable answer. There is no automatic replacement estimate. [[f4-fallback]] adds one.

**How is VRAM calculated roughly?**
Weights = parameters × bytes (fp32 4, fp16 2, int8 1). Training adds gradients of the same size. Adam adds two fp32 values per parameter, 8 bytes. Activations grow with batch size and input length.
Example: 110 million parameters in fp16: weights 0.22 GB, gradients 0.22 GB, Adam 0.88 GB, plus activations and about 1 GB for CUDA.

**What does gradient checkpointing do?**
It stores fewer activations and calculates them again when needed: less memory, more time.

**Is the estimate saved?**
No, F4 has no table. [[f4-history]] adds one.

%%page viva-f8 | Viva: F8 Job Submission | Viva | viva f8 job submission validation status launch stop question explain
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

%%page viva-f9 | Viva: F9 Training Studio | Viva | viva f9 studio terminal logs live polling telemetry metrics question explain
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
In the submitted version the page shows the latest values only. [[f9-loss-chart]] adds the curve.

**Is the cost final?**
While the rental runs it is an estimate: full minutes up to the last valid report × the locked rate. At the end the billing feature (F7) gives the final amount.

**Why is old telemetry hidden?**
A node can have another renter before or after. The query returns only reports made during this job.

%%page viva-queue | Viva: Training Job Queue (Junaed, SRS 2) | Viva | viva queue fifo order pause priority question explain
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

%%page viva-verification | Viva: Hardware Verification (Junaed, SRS 12) | Viva | viva f12 how does hardware verification work verified mismatch pending badge question explain
The SRS gives this feature to Junaed. It decides if one of my nodes can be rented, so I should be able to explain it.

**How does hardware verification work?**
The worker reports the real GPU, memory, CPU, Python versions and free disk. `verify_report` compares them with the host's form. The result is `pending`, `verified` or `mismatch`, with a list of wrong fields. A new rental needs a verified node.

**Why not compare the GPU names directly?**
The driver says "NVIDIA GeForce RTX 4090", the host writes "RTX 4090". `_model` removes the brand, symbols and spaces. It keeps endings such as Ti and SUPER, because those are different cards.

**What if the host edits the hardware later?**
`update_node` compares the values before and after. If they changed, the node goes back to `pending`.

**Can a host cheat the verification?**
Partly. The host controls the PC and could change the worker. It finds mistakes and simple lies, not a skilled attacker.

%%page not-built | In the first proposal, not in the SRS or the code | Viva | missing not implemented proposal gap loss curve bottleneck likely question
Our first project proposal names two things for my features that are not in the code. **The SRS does not ask for them**, so nothing is missing, but they are good "add this" questions.

| Proposal | Now | Recipe |
|---|---|---|
| F9: training-loss curve drawn automatically | only the latest values are shown | [[f9-loss-chart]] |
| F1: RAM-to-VRAM bottleneck validation | RAM and VRAM are checked separately, not against each other | [[f1-rule-ram-vram]] |

If someone asks, say it directly: "The SRS asks for metrics such as the loss value (9.3), and the studio shows them. It parses the metrics but shows only the latest value. I can add the history and draw the curve." Then do it.

Practise both until you can do them without reading every line.
