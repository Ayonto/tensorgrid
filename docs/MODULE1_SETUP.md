# TensorGrid — Module 1 setup guide

Module 1 = **F1** GPU Marketplace & Compute Nodes (Md. Shakibul Islam) ·
**F2** Role-Based Access Control & Accounts (Junaed Ahmed) ·
**F3** Secure Workspace Isolation (Mehedi Hasan).

| Copy | Who | API port | Web port | Module-1 code |
|---|---|---|---|---|
| `TensorGrid/` | merged app | 8000 | 5173 | F1 + F2 + F3 |
| `TensorGrid-SHA/` | Md. Shakibul Islam | 1399 | 5399 | F1 (`routers/nodes.py`, `frontend/src/features/marketplace/`) |
| `TensorGrid-MEH/` | Mehedi Hasan | 1352 | 5352 | F3 (`routers/workspace.py`, `agent/`, `frontend/src/features/workspace/`) |
| `TensorGrid-JUNU/` | Junaed Ahmed | 1371 | 5371 | F2 (`routers/accounts.py`, `routers/admin.py`, `frontend/src/features/accounts/`) + Google sign-in |

Every copy also has the **shared core**: database models, sign-in (`routers/auth.py`,
`deps.py`) and the app shell (`frontend/src/core/`). All copies use the same TiDB database.

---

## 1. Run it (any copy)

```bash
# terminal 1 — API
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000        # 1399 / 1352 / 1371 in member copies

# terminal 2 — web app
cd frontend
npm install
npm run dev                                   # opens on the web port in the table
```

Open `http://localhost:<web port>` — always **localhost**, not 127.0.0.1 (Google sign-in
only accepts the exact origins you register).

Without Google configured you can still sign in: with `DEV_LOGIN=true` in `backend/.env`
the sign-in page lists the seeded users (Platform Admin, Shahriar, Rafiq the host, …).

## 2. `backend/.env` — what each setting does

```ini
DATABASE_URL=mysql+pymysql://…            # shared TiDB connection (already set)
DB_SSL=true
GOOGLE_CLIENT_ID=xxxx.apps.googleusercontent.com   # from step 3 — same value in every copy
DEV_LOGIN=true        # local only: developer sign-in + X-User-Id header for Postman
SESSION_DAYS=7        # how long a sign-in lasts
```

`.env` is git-ignored. The Google **client ID is not a secret** (it is visible in the
browser), so share it with the team in your group chat. No client secret is used.

---

## 3. Google sign-in — Junaed Ahmed (Member-3) sets this up once

1. Go to <https://console.cloud.google.com/> → project picker → **New project** →
   name it `TensorGrid` → Create, and select it.
2. Left menu → **Google Auth Platform** (older UI: *APIs & Services → OAuth consent screen*)
   → **Get started**:
   - App name `TensorGrid`, user support email = your Gmail
   - Audience: **External**
   - Contact email = your Gmail → agree → **Create**.
3. **Audience** → *Test users* → **Add users** → add the Gmail addresses of all three
   members (and the course instructor if they will try it). While the app is in
   *Testing*, only these accounts can sign in.
4. **Clients** (older UI: *Credentials → Create credentials → OAuth client ID*) →
   **Create client**:
   - Application type: **Web application**, name `TensorGrid web`
   - **Authorized JavaScript origins** — add all of these:
     ```
     http://localhost
     http://localhost:5173
     http://localhost:5399
     http://localhost:5352
     http://localhost:5371
     ```
   - Authorized redirect URIs: leave empty (the Google button returns the sign-in token directly).
   - **Create** → copy the **Client ID** (ends in `.apps.googleusercontent.com`).
5. Paste it as `GOOGLE_CLIENT_ID=` in `backend/.env` of **all four copies**, restart each
   backend, and send it to the team.
6. Make your real Google account an administrator (admin rights can only come from an
   existing admin):
   1. Sign in once with **Continue with Google** (this creates your account as a Researcher).
   2. Sign out, sign in as **Platform Admin** under *Developer sign-in*.
   3. Top bar → **Admin** → **Users** tab → your account → **Make admin**.

Origin changes can take a few minutes to apply. If the Google button says
*"origin is not allowed"*, check the exact origin (port included) in step 4.

### What the other members need to do now
- **Md. Shakibul Islam** and **Mehedi Hasan**: just paste the client ID Junaed shares into
  your own `backend/.env` and restart. Your own external APIs (Gemini, SSLCommerz) are
  used by Module 2/3 features and are **not needed for Module 1**.

---

## 4. Trying each feature

**F1 Marketplace (Researcher):** Marketplace → filter by minimum VRAM / maximum price /
available-now, sort by price or VRAM → open a node for its full specs and host reliability.
**F1 My Nodes (Host):** sign in as a host (Rafiq), switch the top bar to **Host** →
*My Nodes* → register / edit / remove a node; each node gets a worker-agent API key.

**F2 Accounts:** avatar menu → *Account*: Profile (name, phone, address), Security
(sign-in method, active sessions, sign out other devices, deactivate), Capabilities
(become a host → admin approves under **Admin → Users**; admins can also grant
or remove Host/Admin and suspend / reactivate / deactivate accounts). Pages and API calls
a user's capability doesn't allow are refused with a message.

**F3 Workspace isolation:** the host-side sandbox is in `agent/`. Run the demo with a
node's key (copy it from *My Nodes*):

```bash
cd agent
python demo_sandbox.py --key tg_live_demo0001 --api http://localhost:8000
```

It creates the job's folder, rejects a `..` path in the run spec, runs a job that tries
to read the host's files directly and through a link, stops it after 3 blocked attempts,
reports them to the platform and deletes the folder. They then appear in the web app under
**Host → Workspace Security**.

## 5. Tests

```bash
cd backend && python -m pytest        # API tests on a temporary SQLite DB (never touches TiDB)
cd agent && python -m pytest          # F3 sandbox tests (merged copy + Mehedi's copy)
```

## 6. API changes since Assignment 3 (Postman)

- Real requests now send `Authorization: Bearer <token>` (from `POST /auth/google` or,
  in development, `POST /auth/dev-login {"user_id": 2}`).
- With `DEV_LOGIN=true` the old `X-User-Id` header still works, so the Assignment-3
  Postman collections run unchanged.
- New: `/auth/*` (config, google, dev-login, me, logout), `/accounts/sessions*`,
  `/admin/users/{id}/capabilities`, `/admin/users/{id}/deactivate`,
  `POST /agent/violations` (worker agent, `X-Agent-Key` header), `GET /workspace/violations`.
- `GET /nodes` gained `sort=price_asc|price_desc|vram_desc|vram_asc` and returns
  `host_reliability`; `POST /accounts` (account without Google) now only works in dev mode.
