# TensorGrid

TensorGrid is a GPU rental marketplace built for CSE471 project, BRAC University. Hosts list machines with their hardware specs, supported Python versions, and hourly rates in BDT. Researchers compare GPUs, reserve compute time, and submit a training job against an active rental.

[Quick start](#run-locally) · [Web app](http://localhost:5173) · [Interactive API docs](http://localhost:8000/docs)

## What you can do

| Area | Available today | Where to start |
| --- | --- | --- |
| Marketplace & nodes | Filter GPUs by VRAM, price, or availability. Inspect host reliability and register or edit your own machines. | **Researcher → Marketplace** or **Host → My Nodes** |
| Accounts & administration | Manage accounts, review applications, monitor nodes and jobs, and resolve complaints. See the [administration API guide](docs/administration.md). | **Account** or **Admin → Users** |
| Workspace isolation | Run the host-side sandbox demo and inspect blocked file access reported by a node. | **Host → Workspace Security** |
| Wallets & billing | Add verified shurjoPay test credit, extend rentals and review charges, refunds and earnings. | **Researcher → Wallet** or **Host → Earnings** · [Sandbox setup](SHURJOPAY_SETUP.md) |
| Fixed-price rentals | Set rates and approve requests per GPU. Reserve whole hours in escrow and see the locked rate, confirmations and time remaining. | **Host → Pricing & Rentals** or **Researcher → Marketplace → Rent this GPU** · [Booking guide](docs/member2_API.md#f11--rentals--fixed-hourly-pricing) |
| Jobs | Create a run specification for an active rental and track its status from draft or queue through completion. | API routes under `/jobs` |

The [booking tests](backend/tests/test_f11_rentals.py) cover per-node settings, confirmations, locked rates and refunds. The [rental-to-job integration test](backend/tests/test_rental_jobs.py) checks job launch after both automatic and manual approval. See the [payment checks](backend/tests/test_f7_payments.py) and [billing checks](backend/tests/test_f7_billing.py) for callback validation, disconnections and concurrent settlement.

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

