# Where is this on the screen?

[Index](../00%20INDEX.md) · Map

Quickest way: press `Ctrl+Shift+F` in VS Code and search for a word you see on the page.

| Page (address) | File in `frontend/src/features/` | Loads |
|---|---|---|
| Marketplace (`/marketplace`) | `marketplace/Marketplace.jsx` | `GET /nodes` |
| · filters on the left | the `<aside>` in Marketplace | |
| · one GPU card | `GpuCard` in Marketplace | |
| · Estimate resources popup | `marketplace/EstimateResources.jsx` | `POST /estimate` |
| One GPU (`/marketplace/1`) | `marketplace/NodeDetail.jsx` | `GET /nodes/1` |
| · price and rent box | NodeDetail; booking itself is `rentals/Booking.jsx` (Mehedi) | |
| My Nodes (`/host/nodes`) | `marketplace/MyNodes.jsx` | `GET /nodes/mine` |
| Register / Edit node | `marketplace/NodeForm.jsx` | `POST /nodes`, `PUT /nodes/1` |
| Hardware check (Junaed) | `marketplace/HardwareVerification.jsx` | `GET /nodes/1/verification` |
| My Jobs (`/jobs`) | `jobs/MyJobs.jsx` | `GET /jobs` |
| New job (`/jobs/new`) | `jobs/NewJob.jsx` | `GET /jobs/rentals`, `POST /jobs` |
| Job queue (`/jobs/queue`, Junaed) | `jobs/JobQueue.jsx` | `GET /jobs/queues/1` |
| Training studio, results, draft (`/jobs/1`) | `jobs/JobDetail.jsx` | `GET /jobs/1/studio` |
| · four number cards, telemetry, saved files | `jobs/StudioPanels.jsx` (`RentalSummary`, `Telemetry`, `Results`) | |
| · live terminal | `jobs/Terminal.jsx` | `GET /jobs/1/logs` |
| · latest metrics under the terminal | `Terminal.jsx`, found by `jobs/transcript.js` | |
| Top bar, tabs, account menu | `core/Shell.jsx`; the tab names are in each feature's `index.jsx` | |
| Sign-in page | `core/SignIn.jsx` | |

`core/…` means `frontend/src/core/…`.

---

Search words: which file change text find location page button label url address component

<!-- made by _build/build.py, edits here are lost -->
