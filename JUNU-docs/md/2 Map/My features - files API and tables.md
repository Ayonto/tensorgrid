# My features: files, API and tables

[Index](../00%20INDEX.md) · Map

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

---

Search words: which features are mine; which file feature list f2 f6 f10 f12 owner who made my work

<!-- made by _build/build.py, edits here are lost -->
