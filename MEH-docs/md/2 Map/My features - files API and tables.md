# My features: files, API and tables

[Index](../00%20INDEX.md) · Map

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

---

Search words: which features are mine; which file feature list f3 f5 f7 f11 owner who made my work

<!-- made by _build/build.py, edits here are lost -->
