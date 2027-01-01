# Test the API (Swagger, Postman) and run the tests

[Index](../00%20INDEX.md) · Learn

## Swagger

1. Open http://localhost:8000/docs.
2. Find `POST /auth/dev-login` → **Try it out** → `{"user_id": 2}` → **Execute**.
3. Copy the `token` from the answer.
4. Press **Authorize** at the top and paste it.

The ids in the practice data are 1 admin, 2 researcher, 3 host. On the hosted database, use your own account.

## Postman or PowerShell

With `DEV_LOGIN=true`, the header `X-User-Id` is enough:

```powershell
(Invoke-RestMethod http://localhost:8000/nodes -Headers @{ 'X-User-Id' = '2' }) | Select-Object id, gpu_model, hourly_rate
```

```powershell
$body = @{ hourly_rate = 110 } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/nodes/1 -Method Put -Headers @{ 'X-User-Id' = '3' } -ContentType 'application/json' -Body $body
```

The second example changes data. Use it with the practice database.

## Automatic tests

They use their own temporary database, never the hosted one.

```powershell
cd G:\Tensorgrid\backend
python -m pytest tests/test_f11_rentals.py -q
```

My test files: `test_f3_workspace.py`, `test_f5_telemetry.py`, `test_f7_billing.py`, `test_f7_payments.py`, `test_f11_rentals.py`. The worker's tests are in `agent/`: run `python -m pytest -q` there.

## Write a test

Add this at the end of `backend/tests/test_f11_rentals.py`:

```python
def test_zero_hours_are_refused(client, listing):
    renter, node = listing[1], listing[2]
    answer = client.post("/rentals", headers=renter, json={"node_id": node, "hours": 0})
    assert answer.status_code == 422
```

---

Search words: swagger postman test authorize token pytest run tests curl x-user-id

<!-- made by _build/build.py, edits here are lost -->
