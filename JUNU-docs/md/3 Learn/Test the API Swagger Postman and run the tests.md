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
python -m pytest tests/test_job_queue.py -q
```

My test files: `test_job_queue.py`, `test_f6_drive_workspaces.py`, `test_node_verification.py`. Recovery is tested in `test_f8_jobs.py` and `test_f7_billing.py`. The worker's tests are in `agent/`: run `python -m pytest -q` there.

## Write a test

Add this at the end of `backend/tests/test_job_queue.py`:

```python
def test_paused_queue_gives_no_job(client, queue):
    user, _, agent, _, path, submit, _ = queue
    submit("first")
    client.patch(path, headers=user, json={"paused": True})
    assert claim(client, agent) is None
```

---

Search words: swagger postman test authorize token pytest run tests curl x-user-id

<!-- made by _build/build.py, edits here are lost -->
