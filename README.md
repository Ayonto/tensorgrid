# TensorGrid

TensorGrid is a GPU rental marketplace built for CSE471 project, BRAC University. Hosts list machines with their hardware specs, supported Python versions, and hourly rates in BDT. Researchers compare GPUs, reserve compute time, and submit a training job against an active rental.

[Quick start](#run-locally) · [Web app](http://localhost:5173) · [Interactive API docs](http://localhost:8000/docs)

## What you can do

| Area | Available today | Where to start |
| --- | --- | --- |
| Marketplace & nodes | Filter GPUs by VRAM, price, or availability. Inspect host reliability and register or edit your own machines. | **Researcher → Marketplace** or **Host → My Nodes** |
| Accounts & administration | Sign in with Google, manage sessions, apply to host, and review host applications. | **Account** or **Admin → Users** |
| Workspace isolation | Run the host-side sandbox demo and inspect blocked file access reported by a node. | **Host → Workspace Security** |
| Wallets & rentals | Fund a sandbox wallet, reserve a GPU at a locked hourly rate, and settle the rental. | API routes under `/wallet` and `/rentals` |
| Jobs | Create a run specification for an active rental and track its status from draft or queue through completion. | API routes under `/jobs` |

For a worked example that connects these features, the [rental-to-job integration test](backend/tests/test_rental_jobs.py) registers a host’s GPU, funds a researcher’s wallet, rents the GPU, and launches a job.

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

## How the pieces fit

```mermaid
flowchart LR
    Web["React web app · 5173"] -->|"Vite proxies /api"| API["FastAPI · 8000"]
    Agent["Host workspace agent"] -->|"Reports blocked access"| API
    API -->|"SQLAlchemy"| DB[("TiDB")]
```

