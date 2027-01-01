# Run the project locally

[Index](../00%20INDEX.md) · Start

You need two terminals. Keep both open.

## Terminal 1: backend

```powershell
cd G:\Tensorgrid\backend
python -m uvicorn main:app --reload --port 8000
```

`--reload` restarts the backend when you save a Python file. Check it: http://localhost:8000/health and http://localhost:8000/docs.

## Terminal 2: frontend

```powershell
cd G:\Tensorgrid\frontend
npm.cmd run dev
```

Open http://localhost:5173. The page updates by itself when you save a `.jsx` file.

## Which database am I using?

| | Hosted (normal) | Practice |
|---|---|---|
| Where | TiDB Cloud, shared with the live website and your team | one file, `backend/practice.db` |
| Set by | `backend/.env`, already set up | three terminal variables, see below |
| Internet needed | yes | no |
| GPUs online | only when a host's worker is running | yes, with `demo_data.py --live` |
| Safe to break | **no** | yes, use `--fresh` to start again |

The commands above use the **hosted** database. You do not need to change anything.

## Practice database

Use this to rehearse, to show running jobs without a GPU, or when there is no internet. Stop a running backend first.

**Terminal 3 first.** It creates fresh data, then keeps the GPUs online and one job training:

```powershell
cd G:\Tensorgrid\backend
$env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
python ..\JUNU-docs\templates\demo_data.py --fresh --live
```

**Wait until it says that the practice data is ready.** Then start the backend in Terminal 1. It needs the same variables:

```powershell
cd G:\Tensorgrid\backend
$env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
python -m uvicorn practice_drive:app --app-dir ..\JUNU-docs\templates --reload --port 8000
```

`practice_drive` is the normal backend with a pretend Google Drive, so workspaces and recovery work without Google. It refuses to start on the hosted database.

**Keep Terminal 3 open.** If it stops, no GPU reports any more, and after 30 seconds the backend ends the practice rental, as it would with a real host. Then stop the backend and run both commands again.

The variables only work in that terminal. **Close the terminal and open a new one to go back to the hosted database.**

In the practice data you find an active rental (RTX 4080), a waiting request (GTX 1650 SUPER), an interrupted job with two checkpoints (`whisper-finetune`), wallet history, and blocked accesses.

## Sign in

Because `DEV_LOGIN=true`, the local sign-in page shows a list of users under the Google button. In the practice data:

- **Shahriar Rahman**: researcher, owns the practice jobs
- **Rafiq Hasan**: host, owns the practice GPUs (switch to **Host** in the top bar)
- **Platform Admin**: admin

On the hosted database you act as real accounts. Sign in as yourself and do not change other people's data.

## New computer

```powershell
cd G:\Tensorgrid
python -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend ci
```

`backend\.env` is not in Git. Without it the backend stops with "DATABASE_URL is not set". Use the practice variables, or copy the file privately.

---

Search words: start run localhost backend frontend database hosted tidb sqlite practice sign in login install

<!-- made by _build/build.py, edits here are lost -->
