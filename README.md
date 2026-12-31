# TensorGrid

TensorGrid is a GPU rental marketplace built for CSE471 project, BRAC University. Hosts list machines with their hardware specs, supported Python versions, and hourly rates in BDT. Researchers compare GPUs, reserve compute time, and submit a training job against an active rental.

[Quick start](#run-locally) · [Web app](http://localhost:5173) · [Interactive API docs](http://localhost:8000/docs)

## What you can do

| Area | Available today | Where to start |
| --- | --- | --- |
| Marketplace & nodes | Filter GPUs by VRAM, price, or availability. Inspect host reliability and register or edit your own machines. | **Researcher → Marketplace** or **Host → My Nodes** |
| Hardware verification | Download the worker, compare registered and detected resources, correct mismatches and review past reports. | **Host → My Nodes → verification status** · [Worker setup](agent/CONNECT.md) |
| Session recovery | Check refunded escrow, recover an interrupted training run from Google Drive and track its replacement. | **Researcher → My Jobs → interrupted job** |
| Training job queue | Order pending jobs, pause automatic starts and decide what happens if training fails. | **Researcher → My Jobs → Job queue** |
| Accounts & administration | Manage accounts, review applications, monitor nodes and jobs, and resolve complaints. See the [administration API guide](docs/administration.md). | **Account** or **Admin → Users** |
| Workspace isolation | Run the host-side sandbox demo and inspect blocked file access reported by a node. | **Host → Workspace Security** |
| Wallets & billing | Add verified shurjoPay test credit, extend rentals and review charges, refunds and earnings. | **Researcher → Wallet** or **Host → Earnings** · [Sandbox setup](SHURJOPAY_SETUP.md) |
| Fixed-price rentals | Set rates and approve requests per GPU. Reserve whole hours in escrow and see the locked rate, confirmations and time remaining. | **Host → Pricing & Rentals** or **Researcher → Marketplace → Rent this GPU** · [Booking guide](docs/member2_API.md#f11--rentals--fixed-hourly-pricing) |
| Jobs | Create a run specification for an active rental and track its status from draft or queue through completion. | API routes under `/jobs` |

The [booking tests](backend/tests/test_f11_rentals.py) cover per-node settings, confirmations, locked rates and refunds. The [rental-to-job integration test](backend/tests/test_rental_jobs.py) checks job launch after both automatic and manual approval. See the [payment checks](backend/tests/test_f7_payments.py) and [billing checks](backend/tests/test_f7_billing.py) for callback validation, disconnections and concurrent settlement.

## Hosted test deployment

The [Vercel frontend](https://tensorgrid-ten.vercel.app) forwards `/api/*` to the
[Render API](https://tensorgrid-api.onrender.com) using [vercel.json](frontend/vercel.json).
The [hosted health check](https://tensorgrid-ten.vercel.app/api/health) tests both services.
Worker commands shown on Vercel send job files directly to Render.

Keep `DEV_LOGIN=false` and `FRONTEND_URL=https://tensorgrid-ten.vercel.app` on Render.
The latter controls browser access and shurjoPay sandbox returns. Keep backend credentials
on Render and in the ignored local `backend/.env`. Use test data only. Local and hosted
instances that share a database also share users, jobs and balances.

In **Google Auth Platform → Clients**, edit the existing web client used by the API.
Preserve the local entries when adding the hosted ones.

| Google setting | Hosted | Local |
| --- | --- | --- |
| Authorized JavaScript origins | `https://tensorgrid-ten.vercel.app` | `http://localhost:5173` |
| Authorized redirect URIs | `https://tensorgrid-ten.vercel.app/drive/callback` | `http://localhost:5173/drive/callback` |

To redeploy the frontend, run `npx vercel deploy --prod` inside the linked `frontend`
folder. On a new machine, first use `npx vercel login` and `npx vercel link` to select
the existing `tensorgrid` project. Local Vite still proxies to FastAPI on port 8000.

## Run locally

### First checkout

With Python 3.11–3.13 and Node.js with npm installed, run these commands from the repository root in PowerShell. They install dependencies and, on a fresh checkout, create a local SQLite demo with sample users and GPU listings.

```powershell
npm.cmd --prefix frontend ci
cd backend
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) {
    @('DATABASE_URL=sqlite:///./tensorgrid.db', 'DB_SSL=false', 'DEV_LOGIN=true') | Set-Content -Encoding ascii .env
    python seed.py
}
```

For TiDB and Google sign-in, use the settings in the [environment template](backend/.env.example). Keep database credentials in your local `backend/.env`.

### Start the servers

Open two PowerShell terminals at the repository root.

**Terminal 1 · FastAPI**

```powershell
cd backend
python -m uvicorn main:app --reload --port 8000
```

**Terminal 2 · React**

```powershell
cd frontend
npm.cmd run dev
```

Open the [web app](http://localhost:5173). In the seeded demo, choose **Shahriar Rahman** under developer sign-in to browse the marketplace, or **Rafiq Hasan** to manage the sample GPUs. The [proxied health endpoint](http://localhost:5173/api/health) should return `{"status":"ok"}`.

## Verify a compute node

Restart the API after updating. Startup creates the `node_verifications` and `node_training_disks` tables automatically. Keep the existing database and make sure the server can read the adjacent `agent/` directory to build the ZIP. Existing and demo nodes start in **Pending Verification** until a current worker sends a complete, non-simulated report.

1. In **Host → My Nodes**, open the node's verification status and choose **Download worker ZIP**.
2. Extract the archive on the GPU machine. Follow the [connection instructions](agent/CONNECT.md) using the node's own API key. Replace older workers between rentals.
3. Review the comparison. For **Mismatch**, select **Review detected values in editor**, check the proposed changes and save. An edit to a resource or **Re-verify** pauses new rentals until the next report. Changes to pricing alone keep verification intact.
4. Open **Verification history** to inspect previous listings, reports and mismatches. Identical recurring reports share one entry. Researchers see the verification status and advertised specs. The detailed comparison is private to the host.

The worker checks the first NVIDIA GPU, its VRAM, the CPU model and physical cores, system RAM, accessible Python versions, the host's training folder, and the free space on that folder's drive. Whole-GiB memory listings allow 0.5 GiB or 2% variation, whichever is greater. The drive must have at least the free space the host entered, in the units Windows Explorer shows. While a job runs, the worker reports the free space from before it started. Nodes registered before this feature need a training folder and free disk under **Edit specifications**, plus the current worker ZIP. Every advertised Python version must be detected.

**Verified** means a worker report matched the listing. A host controlling the worker and key can falsify a report. TensorGrid does not perform hardware attestation. New bookings and approvals independently require a recent real report and an available node.

## Run several jobs on one rental

Restart the API after updating. It creates `rental_queues` and `job_queue_entries` automatically and preserves existing jobs. The updated [worker](agent/CONNECT.md) checks for the next job immediately after finishing synchronization. Existing protocol 2 workers pick up jobs on their next poll.

1. Open **My Jobs → Job queue** and select an active rental. Each rental has its own queue and settings. To arrange everything before the first job starts, select **Pause queue**.
2. Use **Add job**, choose a workspace, configure the script, and select **Review job → Add to queue**. Repeat for each run. A draft enters the queue only when launched.
3. Use the arrow buttons to move waiting jobs. **Remove** keeps a stopped entry in job history. A job that has already started can only be stopped in its training studio.
4. Select **Continue to next job** or **Pause queue** under **When a job fails**. By default the worker continues and can start a new job whenever the rental has time left. Choose a minimum time to hold new starts near the deadline. This setting cannot predict the duration of a script.
5. Select **Resume queue** if paused. You can close the browser. Pausing leaves any running job, rental clock and billing active. The worker waits for the current run to finish syncing before starting another.

When the rental ends, **Rental updates** shows a private notification with the number of jobs that never started. Open it to see their names and submission times. Those jobs stay in history and never move to another rental automatically.

## Recover an interrupted session

The default worker interval is 10 seconds. After three missed reports, the server detects the gap during its next check or when the host reconnects. The job control channel also has a 45-second timeout in case telemetry continues after training loses contact. Billing uses whole minutes through the last valid report, capped at the last job contact if that channel failed. Settlement releases unused escrow once. The marketplace shows the host's completed sessions divided by completed plus interrupted sessions across their nodes.

1. Connect Google Drive in **Workspaces**. Write self-contained checkpoints to the directory in `TG_CHECKPOINT_DIR`. Save to a temporary file outside the checkpoint folder, then move the finished file into place. The worker periodically syncs stable snapshots while the script runs.
2. In **My Jobs**, open the interrupted job. Review the refund and the latest available checkpoint. The app checks tracked Drive files from newest to oldest and skips missing, trashed, empty, inaccessible or size-mismatched files.
3. Choose a live rental on a different node offering the same Python version. If needed, rent one in Marketplace and return to the interrupted job. Select **Resume on this node**. The replacement uses its own rental's locked rate.
4. The replacement script must read the path in `TG_RESUME_CHECKPOINT` and restore the saved training state. A matching file size cannot guarantee that the checkpoint is valid. The original job links to the replacement and its status.

If the disconnected worker has an unsent checkpoint, the updated agent can retry on reconnect. A powered-off computer cannot upload files or perform cleanup until the agent runs again. See [worker recovery and cleanup](agent/CONNECT.md#recovery-and-cleanup).

## How the pieces fit

```mermaid
flowchart LR
    Web["React web app · 5173"] -->|"Vite proxies /api"| API["FastAPI · 8000"]
    Agent["Host workspace agent"] -->|"Hardware, telemetry and blocked access"| API
    API -->|"SQLAlchemy"| DB[("TiDB")]
```

