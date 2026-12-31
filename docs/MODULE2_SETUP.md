# Module 2 setup — Mehedi Hasan (F5 Host Worker Agent & Hardware Telemetry)

My Module-2 feature: **F5**. A worker agent runs on the host's machine with the node's API key.
Every 10 s it reports GPU, VRAM, CPU and RAM usage and GPU temperature. When no supported GPU is
present, the values are **simulated and clearly labelled** as simulated. The platform marks the
node **online / busy / throttled / offline** from those reports and the host's temperature limit.
Hosts see current values, recent history and node state. When a job is queued on the node, the
agent creates the job's isolated folder, enforces the F3 rules while it runs, and removes the
folder afterwards.

| | |
|---|---|
| Agent | `agent/agent.py` (loop: heartbeat + jobs), `agent/metrics.py` (nvidia-smi / psutil / simulated), `agent/sandbox.py` (F3) |
| API | `backend/routers/telemetry.py`, `backend/node_health.py` (state rules + background offline check) |
| Web | `frontend/src/features/telemetry/` (Host → **Telemetry**) |
| Tests | `backend/tests/test_f5_telemetry.py`, `agent/test_agent.py` |
| Ports | API **8000**, web **5173** |

No external API is needed for F5. shurjoPay (F7) comes in Module 3. The only shared setting is
the Google sign-in client ID from Junaed (section 4).

---

## 1. Run my copy

```bash
cd backend
pip install -r requirements.txt          # nothing new since Module 1
uvicorn main:app --reload --port 8000

cd frontend
npm install
npm run dev                              # http://localhost:5173
```
Sign in with **Developer sign-in → Rafiq Hasan** (a host) and switch the top bar to **Host**.

## 2. Set up the worker agent (on the machine with the GPU)

1. Python 3.10 or newer.
2. Install the agent's package:
   ```bash
   cd agent
   pip install -r requirements.txt       # psutil (CPU and RAM usage)
   ```
3. Real GPU readings (optional): an **NVIDIA** GPU with its normal driver. The driver installs
   `nvidia-smi`; check it by running `nvidia-smi` in a terminal. The agent reads GPU utilisation,
   VRAM, temperature, driver and CUDA version from it. No NVIDIA GPU (AMD, Intel, laptop without a
   dGPU)? The agent sends **simulated GPU values** and every report says `simulated: true`, so the
   dashboard shows a **Simulated** badge. `--simulate` forces this on any machine.
4. Get the node key: web app → Host → **Telemetry** → *Node key* → Show / Copy (also on My Nodes in
   the merged app). Seeded nodes: node 1 `tg_live_demo0001`, node 2 `tg_live_demo0002`.
5. Start the agent against my API:
   ```bash
   python agent.py --key tg_live_demo0002 --api http://localhost:8000
   ```
   The Telemetry page also shows a ready command that goes through the web app
   (`--api http://localhost:5173/api`). Other options: `--simulate`, `--no-jobs` (telemetry only),
   `--once` (one report, print it, exit). Jobs run in the training folder set for the node on the website.
6. Stop it with **Ctrl+C**. The node shows **Offline** after 3 missed reports (30 s).

Optional tuning in `backend/.env` (defaults shown):
```ini
AGENT_REPORT_SECONDS=10     # how often agents report
AGENT_MISSED_REPORTS=3      # missed reports before a node is offline
```

## 3. Try it

- Start the agent for node 2 → **Telemetry**: RTX 3060 turns **Available** with live values, history
  charts (15 min / 1 h / 6 h / 24 h) and the detected GPU, CUDA and driver.
- Stop the agent → **Offline** within ~30 s (the background check does this even if nobody has
  the page open).
- Start node 1's agent (`--key tg_live_demo0001`) → **Busy**, because rental 1 is active on it.
- Throttled: node 1's limit is 83 °C. Run `python agent.py --key tg_live_demo0002 --simulate` after
  setting node 2's temperature limit to 50 °C in the merged app (My Nodes → Edit) → **Throttled**
  when a report reaches 50 °C. A throttled node is not given new jobs.
- Jobs: the agent takes jobs queued on its node (`GET /agent/jobs/next`), copies the workspace files
  into the isolated folder (F6, merged app only), runs the script under the F3 guard, reports blocked
  accesses, uploads `outputs/` and `checkpoints/`, reports how it ended and deletes the folder. The
  full run with Google Drive is described in the merged app's guide (`TensorGrid/docs/MODULE2_SETUP.md` §6).

Postman (agent side): header `X-Agent-Key: tg_live_demo0002`,
`POST http://localhost:8000/agent/heartbeat`
```json
{"gpu_util_pct": 35, "vram_used_gb": 4.2, "vram_total_gb": 12, "gpu_temp_c": 61, "cpu_util_pct": 20,
 "ram_used_gb": 9.5, "ram_total_gb": 16, "simulated": true}
```
Host side: header `X-User-Id: 3` → `GET /telemetry/nodes`, `GET /telemetry/nodes/2?minutes=15`.

## 4. Google sign-in (from Module 1)

Junaed creates the Google OAuth client. When he sends the **client ID**, add it to `backend/.env`
and restart:
```ini
GOOGLE_CLIENT_ID=1234567890-abc...apps.googleusercontent.com
```
The client secret is not needed in my copy. Until then Developer sign-in works (`DEV_LOGIN=true`).

## 5. Tests

```bash
cd backend && python -m pytest     # 27 (F5 17 + Module 1 10) — temporary SQLite, never TiDB
cd agent && python -m pytest       # 40 (F5 agent 22 + F3 sandbox 18) — fake platform, real sandbox
```

## 6. Troubleshooting

| You see | Fix |
|---|---|
| "report refused: Unknown or revoked agent API key." | copy the key again (Telemetry / My Nodes) |
| "platform unreachable … retrying" | backend not running, or wrong `--api` port (mine is 8000) |
| GPU values show *Simulated* on an NVIDIA machine | run `nvidia-smi`; install/update the NVIDIA driver |
| `ModuleNotFoundError: psutil` | `pip install -r requirements.txt` inside `agent/` |
| Node stays *Offline* while the agent runs | check that the agent prints "node #… is online"; the key belongs to the node you are looking at |
