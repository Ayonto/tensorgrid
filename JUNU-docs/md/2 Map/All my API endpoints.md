# All my API endpoints

[Index](../00%20INDEX.md) · Map

Open http://localhost:8000/docs to try them. How to sign in there: [Test the API (Swagger, Postman) and run the tests](../3%20Learn/Test%20the%20API%20Swagger%20Postman%20and%20run%20the%20tests.md).

## F2 · queue routes in `backend/routers/jobs.py`

| Method and path | What it does |
|---|---|
| `GET /jobs/queues/{rental_id}` | running job, waiting jobs and settings |
| `PATCH /jobs/queues/{rental_id}` | pause, pause after a failure, minimum time |
| `PUT /jobs/queues/{rental_id}/order` | new order; needs `expected_order` and `job_ids` |
| `DELETE /jobs/queues/{rental_id}/jobs/{job_id}` | remove a waiting job |

Jobs enter the queue with `POST /jobs` or `POST /jobs/{id}/launch`. The worker takes them with `GET /agent/jobs/next`.

## F6 · `backend/routers/drive_workspaces.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /drive/status` | signed in | is my Drive connected? |
| `GET /drive/auth-url` | signed in | address of Google's permission page |
| `POST /drive/connect` | signed in | finish with Google's code |
| `DELETE /drive/connection` | signed in | disconnect |
| `GET /drive/folders?parent=root` | signed in | folders for the picker |
| `GET /workspaces`, `POST /workspaces` | owner | list, add |
| `GET /workspaces/{id}` | owner | files of the folder |
| `PUT /workspaces/{id}/marks` | owner | mark script and config |
| `DELETE /workspaces/{id}` | owner | stop using the folder |
| `GET /workspaces/{id}/results` | owner | saved checkpoints and outputs |
| `GET /workspaces/results/{id}/download` | owner | download one file |
| `GET /agent/jobs/{id}/files` | worker | files to copy, each with a signature |
| `GET /agent/jobs/{id}/files/{file_id}` | worker | download one of them |
| `POST /agent/jobs/{id}/outputs` | worker | upload a result file |

"Worker" means: the header `X-Agent-Key` with the node's key, no user.

## F10 · recovery routes in `backend/routers/jobs.py`

| Method and path | What it does |
|---|---|
| `GET /jobs/{id}/recovery` | latest checkpoint and possible rentals, or the replacement job |
| `POST /jobs/{id}/resume?rental_id=1&checkpoint_id=4` | create the replacement job |

The reliability score has no route of its own. It is part of `GET /nodes`.

## F12 · verification routes in `backend/routers/nodes.py`

| Method and path | Who | What it does |
|---|---|---|
| `GET /nodes/{id}/verification` | owner | registered and detected values, history |
| `POST /nodes/{id}/verification` | owner | ask for a new check |
| `GET /nodes/worker-agent.zip` | host | download the worker |

The detected values arrive with each report at `POST /agent/heartbeat`.

---

Search words: api list endpoints url method get post put delete patch swagger postman curl

<!-- made by _build/build.py, edits here are lost -->
