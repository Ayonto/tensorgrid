# Member-1 API — Md. Shakibul Islam (23301399)

**Features:** F1 GPU Marketplace & Node Management · F8 Job Submission & Training Execution
**Server port:** `1399` (last four digits of 23301399)
**Base URL:** `http://localhost:1399`
**Run:** `uvicorn servers.member1:app --reload --port 1399` (from `backend/`)
**Swagger:** `http://localhost:1399/docs`

Every endpoint needs the auth stand-in header `X-User-Id: <id>`. Endpoints that
write data also need `Content-Type: application/json`. Host-only endpoints
require the caller to have the Host capability (else `403`).

---

## F1 · Marketplace & Nodes

### 1. Browse the marketplace
- **URL:** `/nodes`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
- **Query params (all optional):** `min_vram` (int), `max_price` (float), `q` (GPU model search), `online_only` (bool)

```bash
curl "http://localhost:1399/nodes?min_vram=16&max_price=120&online_only=true" \
  -H "X-User-Id: 2"
```
```python
import requests
r = requests.get("http://localhost:1399/nodes",
                 params={"min_vram": 16, "max_price": 120, "online_only": True},
                 headers={"X-User-Id": "2"})
print(r.json())
```

### 2. Node detail
- **URL:** `/nodes/{node_id}`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
```bash
curl http://localhost:1399/nodes/1 -H "X-User-Id: 2"
```

### 3. My nodes (host)
- **URL:** `/nodes/mine`
- **Method:** `GET`
- **Headers:** `X-User-Id: 3`  *(must be a host)*
```bash
curl http://localhost:1399/nodes/mine -H "X-User-Id: 3"
```

### 4. Register a node (host)
- **URL:** `/nodes`
- **Method:** `POST`
- **Headers:** `X-User-Id: 3`, `Content-Type: application/json`
- **Body:**
```json
{
  "gpu_model": "RTX 4090", "vram_gb": 24, "cpu_model": "Ryzen 9 5900X",
  "cpu_cores": 16, "system_ram_gb": 64, "work_path": "D:\\TensorGrid", "free_disk_gb": 200,
  "python_versions": ["3.10", "3.11", "3.12"], "hourly_rate": 95,
  "temperature_limit_c": 83, "accept_new_rentals": true
}
```
```bash
curl -X POST http://localhost:1399/nodes \
  -H "X-User-Id: 3" -H "Content-Type: application/json" \
  -d '{"gpu_model":"RTX 4090","vram_gb":24,"cpu_model":"Ryzen 9 5900X","cpu_cores":16,"system_ram_gb":64,"work_path":"D:\\TensorGrid","free_disk_gb":200,"python_versions":["3.10","3.11","3.12"],"hourly_rate":95,"temperature_limit_c":83}'
```
Response includes the generated `agent_api_key`; node starts `offline` until the worker agent's first heartbeat.

### 5. Edit a node (host, owner only)
- **URL:** `/nodes/{node_id}`
- **Method:** `PUT`
- **Headers:** `X-User-Id: 3`, `Content-Type: application/json`
- **Body (any subset):** `{ "hourly_rate": 110, "accept_new_rentals": false }`
```bash
curl -X PUT http://localhost:1399/nodes/1 \
  -H "X-User-Id: 3" -H "Content-Type: application/json" \
  -d '{"hourly_rate":110}'
```

### 6. Delete a node (host, owner only)
- **URL:** `/nodes/{node_id}`
- **Method:** `DELETE`
- **Headers:** `X-User-Id: 3`
```bash
curl -X DELETE http://localhost:1399/nodes/2 -H "X-User-Id: 3"
```

---

## F8 · Job Submission & Training Execution

A job is a *run spec* executed **inside an active rental** (created on
Member-2's `/rentals`). This feature never charges the wallet.

### 7. My jobs (list)
- **URL:** `/jobs`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`
- **Query params:** `status` (optional: `running|completed|interrupted|failed|draft|queued`)
```bash
curl "http://localhost:1399/jobs?status=running" -H "X-User-Id: 2"
```

### 8. Create a job (the run spec)
- **URL:** `/jobs`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`, `Content-Type: application/json`
- **Body:**
```json
{
  "rental_id": 1, "name": "resnet-finetune-02",
  "workspace_drive_folder": "Drive/research/resnet-finetune",
  "entry_command": "python train.py", "arguments": "--epochs 30 --batch-size 64",
  "python_version": "3.11", "dependency_file": "requirements.txt",
  "output_dir": "outputs", "checkpoint_dir": "checkpoints", "as_draft": false
}
```
```python
import requests
r = requests.post("http://localhost:1399/jobs",
    headers={"X-User-Id": "2"},
    json={"rental_id": 1, "name": "resnet-finetune-02",
          "entry_command": "python train.py", "arguments": "--epochs 30",
          "python_version": "3.11", "dependency_file": "requirements.txt"})
print(r.status_code, r.json())
```
Validation: the rental must be yours and `active`; `python_version` must be one the node offers (else `422`).

### 9. Job detail
- **URL:** `/jobs/{job_id}`
- **Method:** `GET`
- **Headers:** `X-User-Id: 2`

### 10. Launch a job (Review & launch → running)
- **URL:** `/jobs/{job_id}/launch`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`
```bash
curl -X POST http://localhost:1399/jobs/1/launch -H "X-User-Id: 2"
```

### 11. Stop a running job
- **URL:** `/jobs/{job_id}/stop`
- **Method:** `POST`
- **Headers:** `X-User-Id: 2`
- **Query params:** `outcome` (optional: `completed` default `| interrupted | failed`)
```bash
curl -X POST "http://localhost:1399/jobs/1/stop?outcome=completed" -H "X-User-Id: 2"
```

### 12. Delete a draft/queued job
- **URL:** `/jobs/{job_id}`
- **Method:** `DELETE`
- **Headers:** `X-User-Id: 2`
```bash
curl -X DELETE http://localhost:1399/jobs/1 -H "X-User-Id: 2"
```
