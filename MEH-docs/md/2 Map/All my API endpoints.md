# All my API endpoints

[Index](../00%20INDEX.md) · Map

Open http://localhost:8000/docs to try them. How to sign in there: [Test the API (Swagger, Postman) and run the tests](../3%20Learn/Test%20the%20API%20Swagger%20Postman%20and%20run%20the%20tests.md).

## F3 · `backend/routers/workspace.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /workspace/violations` | signed in | blocked accesses on my nodes or by my jobs; filters `node_id, job_id, limit` |
| `POST /agent/violations` | worker | report a blocked access; the answer says if the job must stop |

## F5 · `backend/routers/telemetry.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /telemetry/nodes` | host | my nodes with the latest report |
| `GET /telemetry/nodes/{id}?minutes=30` | owner, admin | current values and history |
| `GET /agent/config` | worker | the training folder of this node |
| `POST /agent/heartbeat` | worker | send a report; the answer has the node's state |
| `GET /agent/jobs/next` | worker | take the next job (SRS 2 and 8) |
| `POST /agent/jobs/{id}/control` | worker | stop requests and remaining time |
| `POST /agent/jobs/{id}/finish` | worker | report the result |

"Worker" means: the header `X-Agent-Key` with the node's key, no user.

## F7 · `backend/routers/wallet.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /wallet` | signed in | balance, reserved money, earnings |
| `GET /wallet/holds` | signed in | escrow and time left of my open rentals |
| `GET /wallet/transactions?type=refund` | signed in | history |
| `POST /wallet/add-funds` | researcher | start a sandbox payment |
| `GET /wallet/payments` | signed in | my last payments |
| `POST /wallet/payments/{tran_id}/check` | owner | verify a payment again |
| `GET /wallet/shurjopay/return` | browser | return from the payment page |
| `POST /wallet/withdraw` | host | record a test withdrawal |

## F11 · `backend/routers/rentals.py`

| Method and path | Who | What it does |
|---|---|---|
| `POST /rentals` | researcher | rent a GPU and hold the money |
| `GET /rentals?status=active` | researcher | my rentals |
| `GET /rentals/{id}` | renter, host, admin | one rental |
| `POST /rentals/{id}/cancel` | renter | cancel |
| `POST /rentals/{id}/extend` | renter | add hours at the same rate |
| `POST /rentals/{id}/complete` | renter, host, admin | end and bill |
| `POST /rentals/{id}/refund` | admin | reverse a wrong charge |
| `GET /rentals/host/requests` | host | waiting requests |
| `GET /rentals/host/active` | host | active sessions |
| `POST /rentals/{id}/approve`, `/decline` | host | answer a request |
| `PUT /rentals/host/nodes/{id}/pricing` | host | price, automatic approval, accept rentals |
| `GET /rentals/notices`, `POST /rentals/notices/{id}/read` | signed in | messages in the bell |

---

Search words: api list endpoints url method get post put delete patch swagger postman curl

<!-- made by _build/build.py, edits here are lost -->
