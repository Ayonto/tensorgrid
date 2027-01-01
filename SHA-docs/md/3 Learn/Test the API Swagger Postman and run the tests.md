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
python -m pytest tests/test_f1_nodes.py -q
```

My test files: `test_f1_nodes.py`, `test_f4_estimate.py`, `test_f8_jobs.py`, `test_f9_studio.py`. For the queue and the hardware check (Junaed): `test_job_queue.py`, `test_node_verification.py`.

## Write a test

Add this at the end of `backend/tests/test_f1_nodes.py`:

```python
def test_cheap_nodes(client, two_hosts):
    client.post("/nodes", json=NODE, headers=two_hosts["a"])
    answer = client.get("/nodes?max_price=100", headers=two_hosts["r"])
    assert answer.status_code == 200
    assert len(answer.json()) == 1
```

---

Search words: swagger postman test authorize token pytest run tests curl x-user-id

<!-- made by _build/build.py, edits here are lost -->
