# TensorGrid — working copy of Mehedi Hasan (23301352)

My machine's copy of the TensorGrid project. A normal single-developer backend
with **only my features**; the shared database ties the team together.

- **F7** — Wallet, Escrow & Compute Billing
- **F11** — GPU Rentals & Fixed Hourly Pricing
- Server **port 1352** (last four digits of my student id)

## Module 1 — my feature: F3 Secure Workspace Isolation

- Host side: `agent/sandbox.py` (one folder per job, path checks for `..` / absolute /
  link escapes, folder wiped after the job) + `agent/guard_boot.py` (blocks the running
  job's file access outside its folder and starting other programs) · tests: `agent/test_sandbox.py`
  · demo: `python agent/demo_sandbox.py --key <node key> --api http://localhost:1352`
- API: `backend/routers/workspace.py` (agent reports blocked accesses, 3 stop the job;
  hosts/researchers list them) · tests: `backend/tests/test_f3_workspace.py`
- Web: `frontend/src/features/workspace/` (Host → Workspace Security)

Run: `cd backend && uvicorn main:app --reload --port 1352` and
`cd frontend && npm install && npm run dev` → <http://localhost:5352> (sign in as a host, e.g. Rafiq).
Setup: [docs/MODULE1_SETUP.md](docs/MODULE1_SETUP.md).

## backend/ layout (a normal FastAPI project)

```
backend/
├── config.py  database.py  deps.py
├── models.py                            # the SHARED schema (same file the whole team uses)
├── schemas.py                           # my request/response models
├── billing.py                           # escrow / ledger helpers
├── routers/  wallet.py  rentals.py      # my endpoints
├── main.py                              # runs my app on port 1352
├── seed.py  requirements.txt  .env
```

## Run

```bash
cd backend
pip install -r requirements.txt
# .env already points at the shared TiDB cluster.
# one-time, in the TiDB SQL editor:  CREATE DATABASE tensorgrid;
python seed.py                 # optional sample data; prints X-User-Id values
uvicorn main:app --reload --port 1352
```

Swagger: <http://localhost:1352/docs>. Auth: `Authorization: Bearer <token>` (or `X-User-Id: <id>` while `DEV_LOGIN=true`).

- Money model: `balance` (spendable) + `reserved` (escrow); renting locks the
  rate, completing charges actual use, refunds the rest, pays the host.
- `add-funds` records a verified SSLCommerz-sandbox top-up (real gateway = separate assignment).
- `docs/` my API reference · `design/` my mockups · shared TiDB DB · `.env` git-ignored.
