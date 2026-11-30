# TensorGrid 


## backend/ layout (a normal FastAPI project)

```
backend/
├── config.py  database.py  deps.py      # app plumbing
├── models.py                            # the SHARED schema (same file the whole team uses)
├── schemas.py                           # my request/response models
├── routers/  nodes.py  jobs.py          # my endpoints
├── main.py                              # runs my app on port 1399
├── seed.py  requirements.txt  .env
```

## Run

```bash
cd backend
pip install -r requirements.txt
# .env already points at the shared TiDB cluster.
# one-time, in the TiDB SQL editor:  CREATE DATABASE tensorgrid;
python seed.py                 # optional sample data; prints X-User-Id values
uvicorn main:app --reload --port 1399
```

