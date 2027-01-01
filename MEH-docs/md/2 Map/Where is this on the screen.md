# Where is this on the screen?

[Index](../00%20INDEX.md) · Map

Quickest way: press `Ctrl+Shift+F` in VS Code and search for a word you see on the page.

| Page (address) | File in `frontend/src/features/` | Loads |
|---|---|---|
| Workspace Security (`/workspace-security`) | `workspace/WorkspaceSecurity.jsx` | `GET /workspace/violations` |
| Telemetry (`/host/telemetry`) | `telemetry/Telemetry.jsx` | `GET /telemetry/nodes`, `GET /telemetry/nodes/1` |
| · the node tiles | `NodeTile` in Telemetry | |
| · the gauges and current values | `Gauge`, `Current` in Telemetry | |
| · the charts | `telemetry/LineChart.jsx` | |
| Wallet (`/wallet`), host earnings (`/host/wallet`) | `Wallet` in `wallet/index.jsx` | `GET /wallet`, `/wallet/transactions`, `/wallet/payments` |
| · withdraw popup | `Withdraw` in `wallet/index.jsx` | `POST /wallet/withdraw` |
| Add funds (`/wallet/add-funds`) | `wallet/AddFunds.jsx` | `POST /wallet/add-funds` |
| Transactions (`/wallet/transactions`) | `Transactions` in `wallet/Activity.jsx` | `GET /wallet/transactions` |
| · names and colours of the types | `types` in `wallet/Activity.jsx` | |
| "Ending soon" warning, extend popup, countdown | `wallet/Escrow.jsx` | `GET /wallet/holds`, `POST /rentals/1/extend` |
| Booking (`/rentals/new/1`) | `rentals/Booking.jsx` | `GET /nodes/1`, `POST /rentals` |
| My rentals (`/rentals`) | `MyRentals` in `rentals/index.jsx` | `GET /rentals` |
| Pricing & Rentals (`/host/rentals`) | `rentals/HostRentals.jsx` | `GET /rentals/host/requests`, `/rentals/host/active` |
| · price form | `PriceEditor` in HostRentals | `PUT /rentals/host/nodes/1/pricing` |
| · requests and active sessions | `Sessions` in HostRentals | `POST /rentals/1/approve`, `/decline` |
| Bell in the top bar | `rentals/RentalUpdates.jsx` | `GET /rentals/notices` |
| Marketplace, GPU page, My Nodes (Shakibul) | `marketplace/` | `GET /nodes` |
| Jobs and studio (Shakibul), queue (Junaed) | `jobs/` | `GET /jobs` |
| Workspaces (Junaed) | `drive/` | `GET /workspaces` |
| Top bar, tabs, account menu | `core/Shell.jsx`; the tab names are in each feature's `index.jsx` | |
| Sign-in page | `core/SignIn.jsx` | |

`core/…` means `frontend/src/core/…`.

---

Search words: which file change text find location page button label url address component

<!-- made by _build/build.py, edits here are lost -->
