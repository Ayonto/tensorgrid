> For the current integrated app, use the [administration API guide](administration.md). The examples below use legacy local development headers and ports.

# Member-3 API — Junaed Ahmed (23301371)

**Features:** F2 Role-Based Access Control & Accounts · F12 Administration & Platform Monitoring
**Server port:** `1371` (last four digits of 23301371)
**Base URL:** `http://localhost:1371`
**Run:** `uvicorn servers.member3:app --reload --port 1371` (from `backend/`)
**Swagger:** `http://localhost:1371/docs`

Most endpoints need `X-User-Id: <id>`; writes also need `Content-Type: application/json`.
`POST /accounts` is the one open endpoint (it mints users). `/admin/*` requires
the Admin capability (else `403`).

---

## F2 · Accounts & RBAC

### 1. Create account (Google OAuth callback stand-in)
- **URL:** `/accounts`
- **Method:** `POST`
- **Headers:** `Content-Type: application/json`  *(no X-User-Id needed)*
- **Body:** `{ "email": "sr@tg.io", "full_name": "Shahriar Rahman", "avatar_url": null }`
```bash
curl -X POST http://localhost:1371/accounts \
  -H "Content-Type: application/json" \
  -d '{"email":"sr@tg.io","full_name":"Shahriar Rahman"}'
```
Upserts by email, opens a wallet, and returns the user — the `id` is your `X-User-Id`.

### 2. My profile
- **URL:** `/accounts/me`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
```bash
curl http://localhost:1371/accounts/me -H "X-User-Id: 2"
```

### 3. Update my profile
- **URL:** `/accounts/me`
- **Method:** `PUT`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body (any subset):** `{ "phone": "+880 1712 345678", "home_address": "Dhanmondi, Dhaka" }`
```python
import requests
requests.put("http://localhost:1371/accounts/me", headers={"X-User-Id": "2"},
             json={"phone": "+880 1712 345678", "home_address": "Dhanmondi, Dhaka"})
```

### 4. My capabilities (RBAC)
- **URL:** `/accounts/capabilities`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`

### 5. Submit host verification request
- **URL:** `/accounts/become-host`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:**
```json
{
  "legal_name": "Shahriar Rahman", "national_id": "1990123456789",
  "phone": "+880 1712 345678", "home_address": "Dhanmondi, Dhaka",
  "date_of_birth": "01/01/1999", "nid_photo_url": "https://...",
  "payout_method": "bKash", "payout_account": "01712345678"
}
```
```bash
curl -X POST http://localhost:1371/accounts/become-host \
  -H "X-User-Id: 2" -H "Content-Type: application/json" \
  -d '{"legal_name":"Shahriar Rahman","national_id":"1990123456789","payout_method":"bKash","payout_account":"01712345678"}'
```
Sets the user to `host_review` until an admin approves.

### 6. My latest host request
- **URL:** `/accounts/host-request`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`

### 7. Deactivate my account (danger zone)
- **URL:** `/accounts/me`
- **Method:** `DELETE`
- **Headers:** `X-User-Id: 2`  → soft-deactivates (keeps ledger/history).

---

## F12 · Administration  (all require an Admin `X-User-Id`)

### 8. Platform overview (KPIs)
- **URL:** `/admin/overview`
- **Method:** `GET`
- **Headers:** `X-User-Id: 1`
```bash
curl http://localhost:1371/admin/overview -H "X-User-Id: 1"
```
Returns total users, online/total nodes, active jobs, pending host requests, open complaints.

### 9. List / filter users
- **URL:** `/admin/users`
- **Method:** `GET`
- **Headers:** `X-User-Id: 1`
- **Query params:** `capability` (`researchers|hosts|pending|admins|suspended`), `q` (name/email search)
```bash
curl "http://localhost:1371/admin/users?capability=pending" -H "X-User-Id: 1"
```

### 10. Manage user (profile + host app + jobs + wallet)
- **URL:** `/admin/users/{user_id}`
- **Method:** `GET`
- **Headers:** `X-User-Id: 1`

### 11. One user's transaction history
- **URL:** `/admin/users/{user_id}/transactions`
- **Method:** `GET`
- **Headers:** `X-User-Id: 1`

### 12. Suspend a user
- **URL:** `/admin/users/{user_id}/suspend`
- **Method:** `POST`
- **Headers:** `X-User-Id: 1`

### 13. Reactivate a user
- **URL:** `/admin/users/{user_id}/activate`
- **Method:** `POST`
- **Headers:** `X-User-Id: 1`

### 14. Host requests (list)
- **URL:** `/admin/host-requests`
- **Method:** `GET`
- **Headers:** `X-User-Id: 1`
- **Query params:** `status` (`pending` default `| approved | rejected | all`)

### 15. Approve a host request
- **URL:** `/admin/host-requests/{req_id}/approve`
- **Method:** `POST`
- **Headers:** `X-User-Id: 1`
```bash
curl -X POST http://localhost:1371/admin/host-requests/1/approve -H "X-User-Id: 1"
```
Unlocks the Host capability and copies verified contact details to the profile.

### 16. Reject a host request
- **URL:** `/admin/host-requests/{req_id}/reject`
- **Method:** `POST`
- **Headers:** `X-User-Id: 1`, `Content-Type: application/json`
- **Body:** `{ "reason": "NID photo unclear" }`

### 17. All nodes
- **URL:** `/admin/nodes`
- **Method:** `GET`
- **Headers:** `X-User-Id: 1`
- **Query params:** `status` (optional: `online|busy|offline|flagged`)

### 18. All jobs
- **URL:** `/admin/jobs`
- **Method:** `GET`
- **Headers:** `X-User-Id: 1`
- **Query params:** `status` (optional)

### 19. All complaints
- **URL:** `/admin/complaints`
- **Method:** `GET`
- **Headers:** `X-User-Id: 1`
- **Query params:** `status` (`open` default `| in_review | resolved | all`)

### 20. Resolve a complaint
- **URL:** `/admin/complaints/{complaint_id}/resolve`
- **Method:** `POST`
- **Headers:** `X-User-Id: 1`

---

## Complaints (user-facing)

### 21. File a complaint
- **URL:** `/complaints`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:** `{ "subject": "VRAM lower than listed", "type": "specs", "about_node_id": 1, "body": "..." }`
```bash
curl -X POST http://localhost:1371/complaints \
  -H "X-User-Id: 2" -H "Content-Type: application/json" \
  -d '{"subject":"VRAM lower than listed","type":"specs","about_node_id":1}'
```

### 22. My complaints
- **URL:** `/complaints`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
