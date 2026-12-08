# TensorGrid — working copy of Md. Shakibul Islam (23301399)

My machine's copy of the TensorGrid project. It's a normal single-developer
backend that contains **only my features**; the shared database is what ties the
whole team together.

- **F1** — GPU Marketplace & Compute Node Management
- **F4** — AI Based Resource Estimation (Gemini)
- **F8** — Job Submission & Training Execution
- Server **port 1399** (last four digits of my student id)

## Module 1 — my feature: F1 GPU Marketplace & Compute Nodes

- API: `backend/routers/nodes.py` (browse with filters + sort, node detail with host
  reliability, register / edit / remove, worker-agent API key) · tests: `backend/tests/test_f1_nodes.py`
- Web: `frontend/src/features/marketplace/` (Marketplace, Node detail, My Nodes, Register/Edit node)
- Shared core (same in every copy): sign-in (`routers/auth.py`, `deps.py`) and the app shell (`frontend/src/core/`)

Run: `cd backend && uvicorn main:app --reload --port 1399` and
`cd frontend && npm install && npm run dev` → <http://localhost:5399>.
Setup + Google sign-in: [docs/MODULE1_SETUP.md](docs/MODULE1_SETUP.md).

## Module 2 — my feature: F4 AI Based Resource Estimation (Gemini)

- API: `backend/routers/estimate.py` — `POST /estimate`: the researcher's model details + batch size are
  validated, sent to the **Gemini API** from the server (key never reaches the browser), and Gemini's JSON
  answer is checked before it is shown. When no usable estimate comes back (no key, quota, outage,
  nonsense numbers) the request fails with "No estimate could be produced…" and **no numbers**.
  Tests: `backend/tests/test_f4_estimate.py` (Gemini is mocked — no network).
- Web: `frontend/src/features/marketplace/EstimateResources.jsx` — Marketplace sidebar → *Plan your run* →
  **Estimate resources** (advisory VRAM / RAM, breakdown, assumptions, "Show nodes with ≥ N GB VRAM").
- Setup (Gemini API key): **[docs/MODULE2_SETUP.md](docs/MODULE2_SETUP.md)**.

## backend/ layout (a normal FastAPI project)

```
backend/
├── config.py  database.py  deps.py      # app plumbing
├── models.py                            # the SHARED schema (same file the whole team uses)
├── schemas.py                           # my request/response models
├── routers/  nodes.py  jobs.py          # my endpoints
├── main.py                              # runs my app on port 1399
├── seed.py  requirements.txt  .env
```

## Run

```bash
cd backend
pip install -r requirements.txt
# .env already points at the shared TiDB cluster.
# one-time, in the TiDB SQL editor:  CREATE DATABASE tensorgrid;
python seed.py                 # optional sample data; prints X-User-Id values
uvicorn main:app --reload --port 1399
```

Swagger: <http://localhost:1399/docs>. Auth: send `X-User-Id: <id>` on each
request (stand-in for Google OAuth — the real OAuth is a separate assignment).

- `docs/` — my API reference (`.docx` + `.md`): endpoint URL, method, headers, body, snippet.
- `design/` — my Figma-handoff mockups.
- Everyone's copy shares the **same TiDB database**, so this looks and behaves
  like my own clone of the team repo. `.env` is git-ignored — don't commit it.
