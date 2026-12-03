# TensorGrid — working copy of Junaed Ahmed (23301371)

My machine's copy of the TensorGrid project. A normal single-developer backend
with **only my features**; the shared database ties the team together.

- **F2** — Role-Based Access Control & Multi-Capability Accounts
- **F12** — Administration & Platform Monitoring
- Server **port 1371** (last four digits of my student id)

## Module 1 — my feature: F2 RBAC & Multi-Capability Accounts (+ Google sign-in)

- I own the **Google OAuth** setup — follow section 3 of [docs/MODULE1_SETUP.md](docs/MODULE1_SETUP.md)
  and share the client ID with the team.
- API: `backend/routers/accounts.py` (profile, sessions, become-host, deactivate) and
  `backend/routers/admin.py` (approve/reject hosts, change capabilities, suspend /
  reactivate / deactivate) · tests: `backend/tests/test_f2_accounts.py`
- Web: `frontend/src/features/accounts/` (Account: Profile / Security / Capabilities,
  Become a host, Admin → Users)

Run: `cd backend && uvicorn main:app --reload --port 1371` and
`cd frontend && npm install && npm run dev` → <http://localhost:5371>.

## backend/ layout (a normal FastAPI project)

```
backend/
├── config.py  database.py  deps.py
├── models.py                            # the SHARED schema (same file the whole team uses)
├── schemas.py                           # my request/response models
├── routers/  accounts.py  admin.py      # my endpoints (+ user-facing complaints)
├── main.py                              # runs my app on port 1371
├── seed.py  requirements.txt  .env
```

## Run

```bash
cd backend
pip install -r requirements.txt
# .env already points at the shared TiDB cluster.
# one-time, in the TiDB SQL editor:  CREATE DATABASE tensorgrid;
python seed.py                 # optional sample data; prints X-User-Id values
uvicorn main:app --reload --port 1371
```

Swagger: <http://localhost:1371/docs>. Auth: `Authorization: Bearer <token>` (or `X-User-Id: <id>` while `DEV_LOGIN=true`).

- `POST /accounts` is the OAuth-callback stand-in that mints users (its returned
  `id` is your `X-User-Id`); `/admin/*` needs an Admin user (seed makes id 1 admin).
- `docs/` my API reference · `design/` my mockups · shared TiDB DB · `.env` git-ignored.
