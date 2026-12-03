# Member-2 API — Mehedi Hasan (23301352)

**Features:** F7 Wallet, Escrow & Compute Billing · F11 GPU Rentals & Fixed Hourly Pricing
**Server port:** `1352` (last four digits of 23301352)
**Base URL:** `http://localhost:1352`
**Run:** `uvicorn servers.member2:app --reload --port 1352` (from `backend/`)
**Swagger:** `http://localhost:1352/docs`

Every endpoint needs `X-User-Id: <id>`; writes also need `Content-Type: application/json`.
Host-only endpoints require the Host capability.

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
curl http://localhost:1352/wallet -H "X-User-Id: 2"
```
Returns `balance`, `reserved`, `currency`, `spent_this_month`, `host_earnings`.

### 2. Add funds (SSLCommerz sandbox stand-in)
- **URL:** `/wallet/add-funds`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:** `{ "amount": 2000 }`
```bash
curl -X POST http://localhost:1352/wallet/add-funds \
  -H "X-User-Id: 2" -H "Content-Type: application/json" -d '{"amount":2000}'
```
Records a verified `topup` transaction and credits the balance. (The real SSLCommerz redirect is the third-party assignment.)

### 3. Withdraw earnings
- **URL:** `/wallet/withdraw`
- **Method:** `POST`
- **Headers:** `X-User-Id: 3`, `Content-Type: application/json`
- **Body:** `{ "amount": 1000 }`
```python
import requests
requests.post("http://localhost:1352/wallet/withdraw",
              headers={"X-User-Id": "3"}, json={"amount": 1000})
```

### 4. Transaction history (ledger)
- **URL:** `/wallet/transactions`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
- **Query params:** `type` (optional: `topup|escrow|charge|refund|earning|payout`)
```bash
curl "http://localhost:1352/wallet/transactions?type=topup" -H "X-User-Id: 2"
```

---

## F11 · Rentals & Fixed Hourly Pricing

### 5. Rent a GPU (reserve escrow)
- **URL:** `/rentals`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:** `{ "node_id": 1, "hours": 3, "start_mode": "now" }`
```bash
curl -X POST http://localhost:1352/rentals \
  -H "X-User-Id: 2" -H "Content-Type: application/json" \
  -d '{"node_id":1,"hours":3,"start_mode":"now"}'
```
Reserves `hours × rate` from the wallet, **locks** the rate, and auto-activates
when the node is free. Insufficient balance → `402`.

### 6. My rentals
- **URL:** `/rentals`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
- **Query params:** `status` (optional: `requested|active|completed|cancelled|interrupted`)
```bash
curl "http://localhost:1352/rentals?status=active" -H "X-User-Id: 2"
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
curl -X POST http://localhost:1352/rentals/1/cancel -H "X-User-Id: 2"
```
Refunds the held escrow back to the balance.

### 9. Extend an active rental (researcher)
- **URL:** `/rentals/{rental_id}/extend`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:** `{ "hours": 2 }`  → reserves more escrow at the **locked** rate.

### 10. Complete a rental (charge actual, refund rest, pay host)
- **URL:** `/rentals/{rental_id}/complete`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:** `{ "used_minutes": 120 }`  *(omit to bill the full rental)*
```bash
curl -X POST http://localhost:1352/rentals/1/complete \
  -H "X-User-Id: 2" -H "Content-Type: application/json" -d '{"used_minutes":120}'
```

### 11. Set a node's price (host) — future rentals only
- **URL:** `/rentals/host/nodes/{node_id}/pricing`
- **Method:** `PUT`
- **Headers:** `X-User-Id: 3`, `Content-Type: application/json`
- **Body:** `{ "hourly_rate": 120, "accept_new_rentals": true }`
```bash
curl -X PUT http://localhost:1352/rentals/host/nodes/1/pricing \
  -H "X-User-Id: 3" -H "Content-Type: application/json" -d '{"hourly_rate":120}'
```
Active sessions keep their locked rate — the change applies to new rentals only.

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
curl -X POST http://localhost:1352/rentals/5/approve -H "X-User-Id: 3"
```

### 15. Decline a rental request (host)
- **URL:** `/rentals/{rental_id}/decline`
- **Method:** `POST`
- **Headers:** `X-User-Id: 3`  → refunds the researcher's held escrow.
