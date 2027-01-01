# My features: files, API and tables

[Index](../00%20INDEX.md) · Map

| Feature | Backend | Frontend | Main tables |
|---|---|---|---|
| **F1** Marketplace, Nodes, Hardware verification | `routers/nodes.py`, `verification.py` | `features/marketplace/` Marketplace, NodeDetail, MyNodes, NodeForm, HardwareVerification, WorkerSetup | `nodes`, `node_verifications`, `node_training_disks`, `node_booking_policies` |
| **F4** AI Resource Estimation | `routers/estimate.py` | `features/marketplace/EstimateResources.jsx` | none |
| **F8** Job Submission | `routers/jobs.py`, `job_execution.py` | `features/jobs/` MyJobs, NewJob, JobDetail | `jobs`, `job_runs` |
| **F9** Training Studio | `training_studio.py`, routes in `routers/jobs.py` | `features/jobs/` JobDetail, StudioPanels, Terminal, `transcript.js` | `job_logs`, `job_outputs`, `node_telemetry` |
| **Queue** Training Job Queue | `job_queue.py`, `/jobs/queues` routes in `routers/jobs.py` | `features/jobs/JobQueue.jsx` | `rental_queues`, `job_queue_entries` |

Backend paths start with `backend/`, frontend paths with `frontend/src/`.

## Made by my team members

If a question is about one of these, say so. My features only use them.

- **Mehedi (Member 2)**: F3 workspace isolation, F5 worker agent and telemetry, F7 wallet and billing, F11 rentals and pricing. The endpoints that the worker calls to fetch and finish jobs (`/agent/jobs/…`) are in Mehedi's `routers/telemetry.py`.
- **Junaed (Member 3)**: F2 accounts and roles, F6 Google Drive workspaces, F10 recovery, F12 administration.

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

Search words: which file feature list f1 f4 f8 f9 queue owner who made my work

<!-- made by _build/build.py, edits here are lost -->
