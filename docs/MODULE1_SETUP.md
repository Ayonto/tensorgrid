# TensorGrid local setup

Run the merged project with the browser on **localhost:5173** and the API on **localhost:8000**. The examples use Windows PowerShell. Start at the repository root unless a step specifies another folder.

[Project overview](../README.md) · [Sign-in options](#choose-a-sign-in-method) · [Troubleshooting](#troubleshooting)

## Install dependencies

Use Python 3.11, 3.12, or 3.13 and Node.js with npm (Node 22 is one option). Install the backend packages with the same Python interpreter you’ll use to start the API. If you use a virtual environment, activate it in each Python terminal first.

```powershell
python -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
```

## Configure the database

The API reads `backend/.env` at startup. Keep your working configuration on an existing checkout. On a fresh checkout, this command creates the file only if it is missing.

```powershell
if (-not (Test-Path backend/.env)) {
    Copy-Item backend/.env.example backend/.env
}
```

**Team database (TiDB).** Set `DATABASE_URL` to the team’s SQLAlchemy connection string and keep `DB_SSL=true`. The database named in the URL must already exist. FastAPI creates missing tables when it starts. If your cluster requires a specific certificate authority, set `DB_SSL_CA` to the certificate file path. Keep credentials in the Git-ignored `backend/.env`.

**Local database (SQLite).** For a self-contained demo, use these settings in your local `backend/.env`. Starting the API and running the seed script from `backend` makes both use the same database file.

```dotenv
DATABASE_URL=sqlite:///./tensorgrid.db
DB_SSL=false
DEV_LOGIN=true
```

**Optional sample data.** On a development database, run the following from the repository root. The seed adds sample accounts, wallets, an online RTX 4090, and an offline RTX 3060. It skips insertion if the seeded admin already exists.

```powershell
cd backend
python seed.py
```

## Choose a sign-in method

### Google sign-in

If the team already has a Google web client, reuse its client ID. Each teammate sets `GOOGLE_CLIENT_ID` to that value in their own `backend/.env` and restarts the API. Everyone can use the same registered localhost address from their own computer.

1. In the team’s Google Cloud project, open **Google Auth Platform → Clients** and select the **Web application** client. For a new project, configure **Branding** and **Audience**, then create a web client. [Google Auth Platform clients](https://console.cloud.google.com/auth/clients)
2. Under **Authorized JavaScript origins**, add `http://localhost` and `http://localhost:5173` as separate entries. Save. TensorGrid receives the credential through a JavaScript callback. [Google’s web client setup](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid)
3. For a team using personal Gmail accounts, choose **External** under **Audience**. Google permits basic Sign in with Google during testing without listing each teammate as a test user. **Internal** limits sign-in to accounts in the project’s organization. [Google’s audience rules](https://support.google.com/cloud/answer/15549945?hl=en)
4. Open the [web app](http://localhost:5173) and sign in. A new Google account starts as a **Researcher**. To list a GPU, open **Account → Capabilities**, apply to become a host, and have an administrator review the request under **Admin → Users**.

### Developer sign-in

For a local demo, set `DEV_LOGIN=true`, seed the development database, and restart FastAPI. Choose **Shahriar Rahman** to browse as a researcher, **Rafiq Hasan** to manage the seeded GPUs, or **Platform Admin** to review users. Setting `DEV_LOGIN=false` disables developer sign-in and the development-only `X-User-Id` header. Use that setting on publicly accessible deployments.

## Start the app

Start each terminal at the repository root and keep both running.

**Terminal 1 · API**

```powershell
cd backend
python -m uvicorn main:app --reload --port 8000
```

**Terminal 2 · Web app**

```powershell
cd frontend
npm.cmd run dev
```

| Open | Expected result |
| --- | --- |
| [Web app](http://localhost:5173) | Sign-in page, or your active role’s home page if you already have a session |
| [API health](http://localhost:8000/health) | `{"status":"ok"}` from FastAPI |
| [Web-to-API health](http://localhost:5173/api/health) | The same response through Vite’s development proxy |
| [API docs](http://localhost:8000/docs) | The merged API’s endpoints, request schemas, and responses |

## Try the merged features

- **Marketplace and nodes.** Browse **Researcher → Marketplace**, filter by available GPUs, and open a listing for specs and hourly pricing. Switch to **Host → My Nodes** with a host account to register, edit, or remove a machine.
- **Wallet, rental, and job APIs.** In a seeded local database, sign in as Shahriar and use his funded wallet. Find an available GPU with `GET /nodes?online_only=true`, reserve it with `POST /rentals`, then use the active rental’s ID with `POST /jobs`. The [integration test](../backend/tests/test_rental_jobs.py) shows complete example requests.
- **Postman authentication.** Send the TensorGrid session token returned by `POST /auth/google` or `POST /auth/dev-login` as `Authorization: Bearer <token>`. For the original assignment examples, developer mode also accepts `X-User-Id` with a user ID printed by the seed script. The default session lifetime is seven days, configurable with `SESSION_DAYS`.
- **Workspace activity.** From the repository root, run the command below for an offline sandbox demo. To see its events in **Host → Workspace Security**, add `--api http://localhost:8000 --key "<node-key>"` using a development node’s key from **My Nodes**.

```powershell
python agent/demo_sandbox.py
```

## Run tests and build

From the repository root, run the API tests, the host-agent tests, and the production frontend build. The API tests use a temporary SQLite database. The build output goes to `frontend/dist`.

```powershell
python -m pytest backend/tests -q
python -m pytest agent -q
npm.cmd --prefix frontend run build
```

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Google shows `Error 400: origin_mismatch` | Compare the browser’s scheme, hostname, and port with the origins on the client named by `GOOGLE_CLIENT_ID`. Open `http://localhost:5173` if that is the registered origin. |
| The web app opens but API requests fail | Open the direct API health link first, then the proxied link above. If only the proxy fails, compare the running API port with `BACKEND_PORT` in [Vite configuration](../frontend/vite.config.js). |
| The API exits at startup with a database error | Check `DATABASE_URL` and `DB_SSL` for your chosen database. For TiDB, also check network access and that the database exists. Restart the API after changing settings. |
| Developer sign-in has no users | Check that `DEV_LOGIN=true`, then run the seed script against the same development database used by the API. |
