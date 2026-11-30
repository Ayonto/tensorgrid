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

Swagger: <http://localhost:1399/docs>. Auth: send `X-User-Id: <id>` on each
request (stand-in for Google OAuth — the real OAuth is a separate assignment).

- `docs/` — my API reference (`.docx` + `.md`): endpoint URL, method, headers, body, snippet.
- `design/` — my Figma-handoff mockups.
- Everyone's copy shares the **same TiDB database**, so this looks and behaves
  like my own clone of the team repo. `.env` is git-ignored — don't commit it.
