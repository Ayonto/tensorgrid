# TensorGrid — working copy of Mehedi Hasan (23301352)




## backend/ layout (a normal FastAPI project)

```
backend/
├── config.py  database.py  deps.py
├── models.py                            # the SHARED schema (same file the whole team uses)
├── schemas.py                           # my request/response models
├── billing.py                           # escrow / ledger helpers
├── routers/  wallet.py  rentals.py      # my endpoints
├── main.py                              # runs my app on port 1352
├── seed.py  requirements.txt  .env
```

## Run

```bash
cd backend
pip install -r requirements.txt
# .env already points at the shared TiDB cluster.
# one-time, in the TiDB SQL editor:  CREATE DATABASE tensorgrid;
python seed.py                 # optional sample data; prints X-User-Id values
uvicorn main:app --reload --port 1352
```

Swagger: <http://localhost:1352/docs>. Auth: `Authorization: Bearer <token>` (or `X-User-Id: <id>` while `DEV_LOGIN=true`).

- Money model: `balance` (spendable) + `reserved` (escrow); renting locks the
  rate, completing charges actual use, refunds the rest, pays the host.
- `add-funds` records a verified SSLCommerz-sandbox top-up (real gateway = separate assignment).
- `docs/` my API reference · `design/` my mockups · shared TiDB DB · `.env` git-ignored.
