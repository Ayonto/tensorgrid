# Administration and platform monitoring

From `backend`, start FastAPI with `python -m uvicorn main:app --reload` using the project database configuration. Startup creates missing tables, including `admin_events`. From `frontend`, run `npm run dev`. Switch to Admin mode and open Overview. Select a count to inspect its records. Users has separate Host requests and Users tabs. Select a name to see job and transaction history. Account actions appear in the Users list and on each user detail page.

## FastAPI reference

Open [Swagger UI](http://localhost:8000/docs) or [ReDoc](http://localhost:8000/redoc) for every registered route. [OpenAPI JSON](http://localhost:8000/openapi.json) provides the machine-readable contract. Vite proxies `/api` to port 8000.

Send a Google ID token as `{"credential":"<Google ID token>"}` to `POST /auth/google`. Enter the returned session token in Swagger's **Authorize** dialog or send `Authorization: Bearer <session token>`. Keep `DEV_LOGIN=false` outside isolated development. The development login and user ID header allow impersonation.

All routes below require an active administrator. Times are UTC. Wallet amounts are BDT.

| Method | Path | Input and result |
| --- | --- | --- |
| GET | `/admin/overview` | User, node and job totals, online nodes, running jobs, pending applications and open complaints |
| GET | `/admin/users` | Optional `q` matches name or email. Filter `capability` by researchers, hosts, pending, admins, suspended or deactivated |
| GET | `/admin/users/{id}` | Profile, masked host application, wallet balances and jobs with status and node ID |
| GET | `/admin/users/{id}/transactions` | Newest first with signed amount, resulting balance, rental ID, status and reference |
| POST | `/admin/users/{id}/{action}` | Choose suspend, deactivate or activate. Suspension and deactivation revoke sessions |
| PUT | `/admin/users/{id}/capabilities` | Send one or both flags, e.g. `{"is_host":true,"is_admin":false}`. Researcher is the baseline capability |
| GET | `/admin/host-requests` | Filter `status` by pending (default), approved, rejected or all. Includes phone, address, payout and masked ID |
| POST | `/admin/host-requests/{id}/identity` | Pending only. Returns `national_id` with a no-store cache directive. Each reveal is recorded |
| POST | `/admin/host-requests/{id}/approve` | Grants Host while preserving suspension or deactivation |
| POST | `/admin/host-requests/{id}/reject` | Requires `{"reason":"Explain what needs correction"}` |
| GET | `/admin/nodes` | Optional exact `status`. Includes hardware, host, Python versions, pricing and sessions. Agent keys are excluded |
| GET | `/admin/jobs` | Optional exact `status`. Includes researcher, node, host and start time. Unassigned jobs have a null node ID |
| GET | `/admin/complaints` | Filter `status` by open (default), in_review, resolved or all |
| POST | `/admin/complaints/{id}/resolve` | Records the administrator and resolution time. A second resolution returns 409 |
| GET | `/admin/audit` | Newest events first. Optional `limit` from 1 to 500, default 100 |

The interface searches host requests, jobs, nodes and complaints within the fetched list. The audit table stores actor, action, target type, target ID and time in the same database transaction as the change. It excludes National ID values, contact details and complaint text. Administrative rental refunds and forced completion are also recorded.

## Complaints

Hosts and researchers can use Account > Complaints or send `POST /complaints`. A successful submission returns 201. Use `GET /complaints` to view your own reports and resolution times.

```json
{"subject":"Unexpected charge","type":"billing","body":"Please check my last rental."}
```

The subject must contain non-whitespace text and fit in 200 characters. The optional body accepts up to 10,000 characters. Categories are billing, host, specs, drive and other. Optional `about_user_id` and `about_node_id` must refer to existing records.

## Verification

Run `python -m pytest -q` from `backend`. Tests use temporary SQLite. The focused command is `python -m pytest tests/test_f12_admin.py -q`. It exercises authentication, role checks, host decisions, registration, job submission, escrow history, complaints, audit entries and OpenAPI security.

FastAPI returns a JSON `detail` field on errors. Expect 401 for missing or revoked sessions, 403 for insufficient permissions, 404 for missing resources, 409 for conflicting actions and 422 for invalid input.
