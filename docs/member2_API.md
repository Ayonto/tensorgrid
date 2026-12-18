# Member-2 API — Mehedi Hasan (23301352)

**Features:** F7 Wallet, Escrow & Compute Billing · F11 GPU Rentals & Fixed Hourly Pricing
**Base URL** — `http://localhost:8000` · [API docs](http://localhost:8000/docs) · [shurjoPay Sandbox setup](../SHURJOPAY_SETUP.md)

Start `python -m uvicorn main:app --port 8000` from `backend/`. Use a session token as `Authorization: Bearer <token>`. The local examples below use `X-User-Id` with `DEV_LOGIN=true`. Only hosts can access host endpoints. Public payment callbacks use server-side gateway validation.

**Money model:** `balance` = spendable BDT, `reserved` = held in escrow.
Renting moves `balance → reserved`; completing charges the used portion, refunds
the rest, and pays the host.

---

## F7 · Wallet & Billing

### 1. Wallet overview
- **URL:** `/wallet`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
```bash
curl http://localhost:8000/wallet -H "X-User-Id: 2"
```
Returns `balance`, `reserved`, `currency`, `spent_this_month`, `host_earnings`.

### 2. Add funds (shurjoPay Sandbox)
- **URL:** `/wallet/add-funds`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:** `{ "amount": 2000 }`
```bash
curl -X POST http://localhost:8000/wallet/add-funds \
  -H "X-User-Id: 2" -H "Content-Type: application/json" -d '{"amount":2000}'
```
Returns a transaction ID and checkout URL for a test payment. The wallet receives credit once after server-side validation. Use `GET /wallet/payments` and `POST /wallet/payments/{tran_id}/check` to review and reconcile checkouts. See `GET /wallet/holds` for open reservations. Supply a unique `request_id` on each booking, extension or withdrawal and reuse it if retrying the same operation.

### 3. Record a test withdrawal of host earnings
Only hosts can withdraw up to the wallet's `available_earnings`. The sandbox records a debit without transferring money.
- **URL:** `/wallet/withdraw`
- **Method:** `POST`
- **Headers:** `X-User-Id: 3`, `Content-Type: application/json`
- **Body:** `{ "amount": 1000 }`
```python
import requests
requests.post("http://localhost:8000/wallet/withdraw",
              headers={"X-User-Id": "3"}, json={"amount": 1000})
```

### 4. Transaction history (ledger)
- **URL:** `/wallet/transactions`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
- **Query params:** `type` (optional: `topup|escrow|charge|refund|earning|payout`)
```bash
curl "http://localhost:8000/wallet/transactions?type=topup" -H "X-User-Id: 2"
```

---

## F11 · Rentals & Fixed Hourly Pricing

### Try a rental with two accounts

1. As a host, go to **My Nodes** to register or edit a GPU. Set **Accept new rentals** to allow bookings. Choose **Auto-accept when free** for immediate rentals or turn it off to review each request. You can also update price and approval in **Pricing & Rentals**. The selected GPU is shown at the top.
2. Run the worker on the host machine. A free GPU needs a recent live report. A simulated report cannot qualify it for paid compute.
3. In another browser profile, use a researcher account with [sandbox wallet credit](../SHURJOPAY_SETUP.md). Open **Marketplace**, choose the node and click **Rent this GPU**. Check the whole hours, hourly rate, escrow total and wallet balance. If the host changes the terms, review them again before confirming.
4. Choose **Rent now** to start automatically or **Request rental** to wait for approval. Both reserve the full amount once. For manual requests, the host chooses **Accept** or **Decline** in **Pricing & Rentals**. Billing starts on activation. Declining or cancelling a pending request releases the entire hold.
5. Open the bell in either account to see the booking update. Selecting it opens the relevant node or researcher rental. In **Rentals**, choose **Run a job** on an active rental to open job setup with the rental selected. A connected workspace is needed to launch training.
6. To check the price lock, change the rate in the host account. The original rate stays on pending requests, active rentals and their extensions. The next new booking uses the changed rate.

### Availability and confirmations

Node responses include `rental_available` and `auto_accept`. The registration and edit routes accept `auto_accept`. Use `GET /nodes/mine?include_keys=false` to list a host's nodes without returning worker credentials.

`GET /rentals/notices` returns up to 20 updates for the signed-in account, unread first. Each includes the rental and node IDs, original hours, locked rate and initial escrow amount. Outcomes replace pending requests. `POST /rentals/notices/{notice_id}/read` marks only the caller's copy as read. Repeating this action is safe. The API creates the new settings and notice tables at startup.

### 5. Rent a GPU (reserve escrow)
- **URL:** `/rentals`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:** `{ "node_id": 1, "hours": 3, "start_mode": "now" }`
```bash
curl -X POST http://localhost:8000/rentals \
  -H "X-User-Id: 2" -H "Content-Type: application/json" \
  -d '{"node_id":1,"hours":3,"start_mode":"now"}'
```
Reserves `hours × rate` from the wallet and locks the rate. Immediate activation requires an available node, `start_mode: "now"` and host auto-accept. Otherwise an accepted booking request waits for host approval. Insufficient balance returns `402`. Send the displayed `expected_rate` and `expected_auto_accept` to reject stale terms with `409`.

### 6. My rentals
- **URL:** `/rentals`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
- **Query params:** `status` (optional: `requested|active|completed|cancelled|interrupted`)
```bash
curl "http://localhost:8000/rentals?status=active" -H "X-User-Id: 2"
```

### 7. Rental detail
- **URL:** `/rentals/{rental_id}`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`

### 8. Cancel a rental (researcher)
- **URL:** `/rentals/{rental_id}/cancel`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`
```bash
curl -X POST http://localhost:8000/rentals/1/cancel -H "X-User-Id: 2"
```
Pending requests get a full refund. Active rentals pay for confirmed minutes and receive unused escrow back.

### 9. Extend an active rental (researcher)
- **URL:** `/rentals/{rental_id}/extend`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:** `{ "hours": 2 }`  → reserves more escrow at the **locked** rate.

### 10. Complete a rental (charge actual, refund rest, pay host)
- **URL:** `/rentals/{rental_id}/complete`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- Send an empty body. The server measures billable minutes from live node reports.
```bash
curl -X POST http://localhost:8000/rentals/1/complete -H "X-User-Id: 2"
```

Administrators can reverse an incorrect charge once through `POST /rentals/{rental_id}/refund` with a `reason` in the JSON body.

### 11. Set a node's price (host) — future rentals only
- **URL:** `/rentals/host/nodes/{node_id}/pricing`
- **Method:** `PUT`
- **Headers:** `X-User-Id: 3`, `Content-Type: application/json`
- **Body:** `{ "hourly_rate": 120, "accept_new_rentals": true, "auto_accept": false }`
```bash
curl -X PUT http://localhost:8000/rentals/host/nodes/1/pricing \
  -H "X-User-Id: 3" -H "Content-Type: application/json" -d '{"hourly_rate":120}'
```
Pending requests and active sessions keep their locked rate. Use `accept_new_rentals` to control availability and `auto_accept` to control approval. Nodes default to automatic approval. Both settings are visible on the node detail response.

### 12. Pending rental requests (host)
- **URL:** `/rentals/host/requests`
- **Method:** `GET`
- **Headers:** `X-User-Id: 3`

### 13. Active sessions on my nodes (host)
- **URL:** `/rentals/host/active`
- **Method:** `GET`
- **Headers:** `X-User-Id: 3`

### 14. Approve a rental request (host)
- **URL:** `/rentals/{rental_id}/approve`
- **Method:** `POST`
- **Headers:** `X-User-Id: 3`
```bash
curl -X POST http://localhost:8000/rentals/5/approve -H "X-User-Id: 3"
```

### 15. Decline a rental request (host)
- **URL:** `/rentals/{rental_id}/decline`
- **Method:** `POST`
- **Headers:** `X-User-Id: 3`  → refunds the researcher's held escrow.
