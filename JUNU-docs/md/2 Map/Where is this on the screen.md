# Where is this on the screen?

[Index](../00%20INDEX.md) · Map

Quickest way: press `Ctrl+Shift+F` in VS Code and search for a word you see on the page.

| Page (address) | File in `frontend/src/features/` | Loads |
|---|---|---|
| Job queue (`/jobs/queue`) | `jobs/JobQueue.jsx` | `GET /jobs/queues/1` |
| · settings (failure, minimum time) | `QueuePanel` in JobQueue | `PATCH /jobs/queues/1` |
| · arrow buttons | `Move` in JobQueue | `PUT /jobs/queues/1/order` |
| Workspaces (`/workspaces`) | `drive/Workspaces.jsx` | `GET /drive/status`, `GET /workspaces` |
| · connect box | `ConnectDrive` in Workspaces | `GET /drive/auth-url` |
| · file table, Script and Config buttons | `Files` in Workspaces | `PUT /workspaces/1/marks` |
| · checkpoints and outputs | `Results` in Workspaces | `GET /workspaces/1/results` |
| · folder popup | `drive/FolderPicker.jsx` | `GET /drive/folders` |
| Return from Google (`/drive/callback`) | `drive/DriveCallback.jsx` | `POST /drive/connect` |
| Session recovery box on an interrupted job (`/jobs/9`) | `Recovery` in `jobs/JobDetail.jsx` | `GET /jobs/9/recovery` |
| Reliability text on a GPU card | `Reputation` in `marketplace/Marketplace.jsx` | `GET /nodes` |
| Hardware verification (`/host/nodes/1/verification`) | `marketplace/HardwareVerification.jsx` | `GET /nodes/1/verification` |
| · registered and detected table | `Comparison` in HardwareVerification | |
| · worker setup, ZIP button | `marketplace/WorkerSetup.jsx` | `GET /nodes/worker-agent.zip` |
| Verified badge | `VerificationBadge` in `core/ui.jsx` | |
| Marketplace, My Nodes, jobs, studio (Shakibul) | `marketplace/`, `jobs/` | `GET /nodes`, `GET /jobs` |
| Wallet, rentals, telemetry (Mehedi) | `wallet/`, `rentals/`, `telemetry/` | |
| Top bar, tabs, account menu | `core/Shell.jsx`; the tab names are in each feature's `index.jsx` | |
| Sign-in page | `core/SignIn.jsx` | |

`core/…` means `frontend/src/core/…`.

---

Search words: which file change text find location page button label url address component

<!-- made by _build/build.py, edits here are lost -->
