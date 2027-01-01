# All my API endpoints

[Index](../00%20INDEX.md) · Map

Open http://localhost:8000/docs to try them. How to sign in there: [Test the API (Swagger, Postman) and run the tests](../3%20Learn/Test%20the%20API%20Swagger%20Postman%20and%20run%20the%20tests.md).

## F1 · `backend/routers/nodes.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /nodes` | signed in | marketplace; filters `min_vram, max_price, q, online_only, sort` |
| `GET /nodes/{id}` | signed in | one GPU |
| `GET /nodes/mine` | host | my GPUs with worker keys |
| `POST /nodes` | host | register a GPU, creates the key |
| `PUT /nodes/{id}` | owner | change some fields |
| `DELETE /nodes/{id}` | owner | remove; 409 while rented |
| `GET /nodes/{id}/verification` | owner | hardware check and history (Junaed, SRS 12) |
| `POST /nodes/{id}/verification` | owner | ask for a new check (Junaed, SRS 12) |
| `GET /nodes/worker-agent.zip` | host | download the worker program (Junaed, SRS 12) |

## F4 · `backend/routers/estimate.py`

| Method and path | Who | What it does |
|---|---|---|
| `POST /estimate` | signed in | asks Gemini for VRAM and RAM |

## F8, F9 and Junaed's Queue · `backend/routers/jobs.py`

| Method and path | What it does |
|---|---|
| `GET /jobs?status=running` | my jobs |
| `GET /jobs/rentals` | my active rentals, for the New job form |
| `POST /jobs` | create; `as_draft: true` only saves it |
| `GET /jobs/{id}` | one job |
| `POST /jobs/{id}/launch` | draft → queued |
| `POST /jobs/{id}/stop` | cancel or stop |
| `DELETE /jobs/{id}` | delete a draft or waiting job |
| `GET /jobs/{id}/studio` | F9: job, rental, cost, telemetry, files |
| `GET /jobs/{id}/logs?after=0` | F9: next log pieces after a number |
| `GET /jobs/{id}/recovery`, `POST /jobs/{id}/resume` | continue from a checkpoint (recovery, F10) |
| `GET /jobs/queues/{rental_id}` | Queue: running and waiting jobs |
| `PATCH /jobs/queues/{rental_id}` | Queue: pause, pause on failure, minimum time |
| `PUT /jobs/queues/{rental_id}/order` | Queue: new order |
| `DELETE /jobs/queues/{rental_id}/jobs/{job_id}` | Queue: remove a waiting job |

Every job endpoint needs the researcher role and only shows the user's own jobs.

---

Search words: api list endpoints url method get post put delete patch swagger postman curl

<!-- made by _build/build.py, edits here are lost -->
