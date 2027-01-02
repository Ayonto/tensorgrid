# Error handling and deployment

**Open the HTML pages:**

| Page | About |
| --- | --- |
| **[Module 1 · F3](https://htmlpreview.github.io/?https://github.com/Ayonto/tensorgrid/blob/mehedi-errors-text/docs/module-1-F3.html)** | Workspace Isolation |
| **[Module 2 · F5](https://htmlpreview.github.io/?https://github.com/Ayonto/tensorgrid/blob/mehedi-errors-text/docs/module-2-F5.html)** | Worker Agent & Telemetry |
| **[Module 3 · F7](https://htmlpreview.github.io/?https://github.com/Ayonto/tensorgrid/blob/mehedi-errors-text/docs/module-3-F7.html)** | Wallet & Billing |
| **[Module 3 · F11](https://htmlpreview.github.io/?https://github.com/Ayonto/tensorgrid/blob/mehedi-errors-text/docs/module-3-F11.html)** | Rentals & Pricing |
| **[Live modification](https://htmlpreview.github.io/?https://github.com/Ayonto/tensorgrid/blob/mehedi-errors-text/docs/live-modification.html)** | 31 practice tasks |
| **[Errors & deployment](https://htmlpreview.github.io/?https://github.com/Ayonto/tensorgrid/blob/mehedi-errors-text/docs/errors-and-deployment.html)** | Viva answers |

[Text version of this page](errors-and-deployment.txt)

Error handling: what the project does when something goes wrong. Deployment: how the project runs on the internet and not only on your laptop.

Checked with branch `mehedi-modules-3-4`, commit `11d1721`. Most code here is from your features. Above each code box you can see who wrote it.

## On this page

- [1. The big idea of error handling](#1-the-big-idea-of-error-handling)
- [2. The error numbers in your features](#2-the-error-numbers-in-your-features)
- [3. The database: all or nothing](#3-the-database-all-or-nothing)
- [4. Payment errors: never trust, always verify](#4-payment-errors-never-trust-always-verify)
- [5. The background check must never stop](#5-the-background-check-must-never-stop)
- [6. The page: turn errors into clear messages](#6-the-page-turn-errors-into-clear-messages)
- [7. The worker agent: the internet will fail](#7-the-worker-agent-the-internet-will-fail)
- [8. The big picture of the deployment](#8-the-big-picture-of-the-deployment)
- [9. render.yaml: how the API starts](#9-renderyaml-how-the-api-starts)
- [10. vercel.json: how the website finds the API](#10-verceljson-how-the-website-finds-the-api)
- [11. Code that changes when it is online](#11-code-that-changes-when-it-is-online)
- [12. How we deploy a new version](#12-how-we-deploy-a-new-version)
- [13. Weak points: say them before the teacher does](#13-weak-points-say-them-before-the-teacher-does)
- [14. Two changes the teacher may ask for](#14-two-changes-the-teacher-may-ask-for)
- [15. Viva questions (18)](#15-viva-questions-18)

---

## 1. The big idea of error handling

An error can happen in four places. Each place has its own protection.

| Where | What can go wrong | What we do |
| --- | --- | --- |
| **Page** (React) | No internet, a wrong value, an old session | Show a red message. Keep the button disabled for a wrong value. |
| **API** (FastAPI) | A wrong input, a wrong user, a rule is broken | Stop with `HTTPException`, a number and a clear message. |
| **Database** | Two people change the same row, the same request comes twice | Locks, unique rules and **rollback**: all changes are saved, or none. |
| **Outside** (shurjoPay, the host's computer) | No answer, a strange answer, no GPU | Time limits, try again, and never trust the answer before checking it. |

> **Say in the viva:** “We check errors in four places: the page, the API, the database and the outside services. The most important rule is for money: if anything fails, we undo everything, so no money is lost.”

---

## 2. The error numbers in your features

Every error has a number (the status code) and a message. **4xx** means: the request has a problem. **5xx** means: the server or an outside service has a problem.

| Code | Meaning | Example in your code | The message |
| --- | --- | --- | --- |
| **400** | The payment details are wrong | `shurjopay.py` 115 | The shurjoPay order or amount does not match. No credit applied. |
| **401** | Not signed in, or a wrong agent key | `deps.py` 65 | Please sign in. |
| **402** | Not enough money | `billing.py` 66 | Insufficient balance. Need ৳5000.00, available ৳1000.00. |
| **403** | Signed in, but not allowed | `rentals.py` 191 | You can only price your own nodes. |
| **404** | It does not exist, or it is not yours | `rentals.py` 213 | Rental not found. |
| **409** | The state has changed, or there is a conflict | `rentals.py` 111 | The price changed. Refresh the listing to review the new rate. |
| **422** | The input has a wrong form | `schemas.py` 193 | amount: Input should be greater than or equal to 10 |
| **502** | shurjoPay did not answer correctly | `shurjopay.py` 43 | Could not reach shurjoPay Sandbox. Try again shortly. |
| **503** | The payment settings are missing | `shurjopay.py` 48 | Check your sandbox settings in backend/.env and restart the API. |
| **500** | A mistake in our code that nobody expected | FastAPI itself | Internal Server Error |

> **401 or 403?** 401 means “I do not know who you are”. 403 means “I know you, but you may not do this”. **422 or 409?** 422 means “the value is wrong”. 409 means “the value is fine, but the situation does not allow it now”.

> **Say in the viva:** “422 comes automatically from Pydantic, because of the rules in schemas.py. For our own business rules I raise an HTTPException with 402, 403, 404 or 409.”

---

## 3. The database: all or nothing

A booking makes many changes: a new rental, a smaller balance, a bigger reserve, a new ledger row. They must all be saved together.

#### `backend/billing.py` · lines 25–33 *(written by you)*

```python
def claim_request(db, user_id, request_id):
    if not request_id:
        return
    db.add(BillingRequest(user_id=user_id, request_id=request_id))
```

> The page sends its own random number (`request_id`) with a booking or a withdrawal. Save it first.

```python
try:
    db.flush()
except IntegrityError:
    db.rollback()
    raise HTTPException(409, "Request already processed. Refresh to see the current balance.")
```

> The database allows each number only once per user. If the same request comes twice, the database gives an `IntegrityError`. We undo everything and answer 409. So a double click cannot pay twice.

#### `backend/billing.py` · lines 64–70 *(written by you)*

```python
def reserve_escrow(db, wallet, amount, *, reference, rental_id):
    if amount <= 0 or wallet.balance < amount:
        raise HTTPException(402, f"Insufficient balance. Need ৳{amount:.2f}, available ৳{wallet.balance:.2f}.")
```

> Not enough money: stop with 402. At this moment the rental is already added, but **not committed**.

```python
wallet.balance -= amount
wallet.reserved += amount
return record_txn(db, wallet, type="escrow", amount=-amount, status="held",
                  reference=reference, rental_id=rental_id)
```

> Enough money: move it from `balance` to `reserved` and write a ledger row.

#### `backend/database.py` · lines 34–39 *(written by Shakibul)*

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
```

> Every request gets its own database session.

```python
finally:
    db.close()
```

> `finally` always runs, also after an error. Closing a session without `commit` undoes all its changes.

#### `backend/billing.py` · lines 158–164 *(written by you)*

```python
def verify_hold(db, rental, wallet):
    # Never use a different rental's funds to cover missing escrow.
    holds = (db.query(Transaction).filter_by(wallet_id=wallet.id, rental_id=rental.id,
                                             type="escrow", status="held").with_for_update().all())
    if (not any(t.id == rental.escrow_txn_id for t in holds)
```

> Before money moves at the end of a rental, find the money that was held for exactly this rental.

```python
    or -sum(t.amount for t in holds) != rental.max_cost or wallet.reserved < rental.max_cost):
raise HTTPException(409, "The rental's escrow is inconsistent. No funds were moved.")
```

> If the numbers do not match, stop. It is better to do nothing than to move wrong money.

> **I tested this:** a booking of ৳5,000 with a balance of ৳1,000 gives 402. After that there are 0 rentals, and the same request number can be used again.

> **Say in the viva:** “We commit only once, at the end. If an error happens before the commit, the session closes and the database undoes everything. So a failed booking leaves no rental and holds no money.”

---

## 4. Payment errors: never trust, always verify

shurjoPay is another company's server. It can be slow, closed, or send a strange answer.

#### `backend/shurjopay.py` · lines 35–43 *(written by you)*

```python
try:
    response = requests.post(API + path, json=body, headers=headers,
                             timeout=(6, 20), allow_redirects=False)
```

> Wait at most 6 seconds to connect and 20 seconds for the answer. Without a limit, our server could wait forever.

```python
if response.status_code == 200:
    return response.json()
```

> Use the answer only if the code is 200.

```python
except (requests.RequestException, ValueError):
    pass
```

> No internet, or an answer that is not JSON: do not crash.

```python
# Never send authorization details, checkout URLs or raw provider errors to logs.
raise HTTPException(502, "Could not reach shurjoPay Sandbox. Try again shortly.")
```

> Give the user a simple message. Secret details do not go into the log or to the user.

#### `backend/shurjopay.py` · lines 154–164 *(written by you)*

```python
payment.gateway_id, payment.status = gateway_id, "verified"
try:
    db.flush()  # unique gateway ID claimed before wallet and ledger writes
```

> Save shurjoPay's payment number first. This number must be unique.

```python
except IntegrityError:
    db.rollback()
    raise HTTPException(409, "This payment has already been credited.")
```

> If the same payment was used before, undo and answer 409. So one payment can never add money twice.

```python
wallet = get_or_create_wallet(db, payment.user_id, lock=True)
wallet.balance += amount
record_txn(db, wallet, type="topup", amount=amount, status="verified",
           reference="shurjoPay Sandbox · test payment", gateway_ref=order_id)
db.commit()
```

> Only now add the money, write the ledger row and commit.

#### `backend/routers/wallet.py` · lines 109–116 *(written by you)*

```python
try:
    status = shurjopay.reconcile(db, payment)
    if status != "pending":
        params["checkout"] = status
```

> The user comes back from shurjoPay. Ask shurjoPay's server if the payment is real.

```python
except HTTPException:
    db.rollback()  # keep pending for the owner's Check payment action
```

> If that fails, the payment stays `pending`. Nothing is lost. The user can press **Check payment** later.

```python
return RedirectResponse(config.FRONTEND_URL + "/wallet?" + urlencode(params), status_code=303,
                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
```

> The user always goes back to the Wallet page, never to an error page.

> **Say in the viva:** “I do not trust the browser, because a user can change the address. My server asks shurjoPay directly. If shurjoPay does not answer, the payment stays pending and the user can check it again.”

---

## 5. The background check must never stop

A small thread runs every 10 seconds. It marks silent nodes as offline and ends finished rentals.

#### `backend/node_health.py` · lines 97–106 *(written by you and Shakibul)*

```python
while not stop.wait(report_every()):
    db = SessionLocal()
```

> Wait 10 seconds, then open a new database session.

```python
try:
    mark_offline(db)
    expire_jobs(db, datetime.utcnow())
```

> Do the work.

```python
except Exception as e:  # noqa: BLE001 — a DB hiccup must not kill the watcher
    print(f"[node health] check failed: {e}")
    db.rollback()
```

> If anything fails, for example the database is closed for a moment, print it, undo, and continue. The next round tries again.

```python
finally:
    db.close()
```

> Always close the session.

#### `backend/node_health.py` · lines 78–85 *(written by you)*

```python
for (rental_id,) in ids:
    try:
        rental, node = lock_rental(db, rental_id)
        settle_if_due(db, rental, node, now)
        db.commit()
```

> End each rental separately, each with its own commit.

```python
except Exception:
    db.rollback()
    logging.exception("Failed to settle rental %s. Will retry on next pass.", rental_id)
```

> If one rental has a problem, undo only that one, write it in the log, and go on with the next one.

> **Say in the viva:** “One bad rental must not stop the others. So every rental has its own try and except, and the thread tries again every 10 seconds.”

---

## 6. The page: turn errors into clear messages

#### `frontend/src/core/api.js` · lines 44–58 *(written by Shakibul)*

```js
let res
try {
  res = await fetch(`/api${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) })
} catch {
  throw new ApiError(0, errorMessage(null, 0))
}
```

> `fetch` fails only if there is no connection. Then show: “Cannot reach the server.”

```js
const data = await res.json().catch(() => null)
```

> Read the answer as JSON. If it is not JSON, use `null` and do not crash.

```js
if (!res.ok) {
  // the dev proxy answers 500/502/504 without a JSON body when the backend is down
  if (res.status >= 500 && data === null) throw new ApiError(res.status, 'The server is not responding. Is the backend running?')
```

> A server error without JSON: show “The server is not responding.”

```js
if (res.status === 401 && token) window.dispatchEvent(new Event('tg:session-ended'))
```

> 401 with a token means that the session ended. Tell the whole app.

```js
  throw new ApiError(res.status, errorMessage(data, res.status))
}
return data
```

> For every other error, throw an `ApiError` with the message. If all is fine, return the data.

#### `frontend/src/core/api.js` · lines 24–36 *(written by Shakibul)*

```js
function errorMessage(data, status) {
  const d = data?.detail
  if (typeof d === 'string') return d
```

> Our own errors are already a sentence. Show it.

```js
if (Array.isArray(d)) {
  // FastAPI 422: [{loc: ['body','phone'], msg: 'Value error, Enter a valid…'}]
  return d.map((e) => {
    const field = e.loc?.[e.loc.length - 1]
    const msg = String(e.msg || '').replace(/^Value error, /, '')
    return typeof field === 'string' ? `${field.replace(/_/g, ' ')}: ${msg}` : msg
  }).join(' · ')
}
```

> A 422 error is a list. Change it to a sentence: the field name, then the problem.

```js
if (status === 0) return 'Cannot reach the server. Is the backend running?'
return `Request failed (${status}).`
```

> Otherwise, use a general message.

#### `frontend/src/features/wallet/useSnapshot.js` · lines 14–20 *(written by you)*

```js
try {
  const data = await Promise.all(urls.map(url => api(url)))
  if (!closed) setState({ key, data })
```

> Load all the data of the page together.

```js
} catch (e) {
  if (!closed) setState(old => ({ key, data: old.key === key ? old.data : null, error: e.message }))
}
```

> If it fails, **keep the old data on the screen** and show the message beside it. So a short network problem does not make the page empty.

```js
if (!closed && interval) timer = setTimeout(refresh, interval)
```

> Try again after 15 seconds.

#### `frontend/src/core/auth.jsx` · lines 48–54 *(written by Shakibul)*

```jsx
const ended = () => {
  tokenStore.clear()
  setUser(null)
  setNotice('Your session has ended. Please sign in again.')
}
```

> The session ended: delete the token, sign the user out, and say why.

```jsx
window.addEventListener('tg:session-ended', ended)
return () => window.removeEventListener('tg:session-ended', ended)
```

> Listen for the message from `api.js`. Stop listening when the app closes.

> **Say in the viva:** “Every request goes through one function, api(). So all errors are handled in one place, and every page shows them in the same red Alert box.”

---

## 7. The worker agent: the internet will fail

The agent runs on the host's computer for many hours. It must survive a bad connection.

#### `agent/agent.py` · lines 134–141 *(written by Shakibul)*

```python
def retry(operation, *args):
    for attempt in range(3):
        try:
            return operation(*args)
```

> Try the same work up to 3 times.

```python
except (OSError, ApiError) as exc:
    if attempt == 2 or (isinstance(exc, ApiError) and exc.status < 500):
        raise
```

> Stop at once if the server said “no” (a code below 500), because asking again does not help. Also stop after the third time.

```python
time.sleep(0.5 * (attempt + 1))
```

> Wait 0.5 seconds, then 1 second, before the next try.

#### `agent/agent.py` · lines 381–387 *(written by you)*

```python
except ApiError as e:
    log(f"report refused: {e.detail}")
    if e.status == 401:
        stop.set()
        return
```

> The server refused the report. If it is 401, the key is wrong or was changed, so stop the agent.

```python
except OSError as e:
    log(f"platform unreachable ({getattr(e, 'reason', e)}); retrying")
```

> No connection: write one line and try again at the next heartbeat.

#### `agent/metrics.py` · lines 22–29 *(written by you)*

```python
exe = shutil.which(args[0])
if not exe:
    return None
```

> The program `nvidia-smi` is not installed: return `None`.

```python
try:
    out = subprocess.run([exe, *args[1:]], capture_output=True, text=True, timeout=10)
except (OSError, subprocess.SubprocessError):
    return None
```

> It does not start, or takes longer than 10 seconds: return `None`, do not crash.

```python
return out.stdout if out.returncode == 0 and out.stdout.strip() else None
```

> Use the text only if the program ended well.

#### `agent/sandbox.py` · lines 229–236 *(written by Shakibul and you)*

```python
finally:
    # Cancellation raises out of supervise. Collect any F3 events before cleanup.
    if self.log.exists():
        for line in self.log.read_text(encoding="utf-8").splitlines():
```

> `finally`: read the list of blocked attempts, also if the job was stopped.

```python
try:
    blocked.append(json.loads(line))
except json.JSONDecodeError:
    continue  # forced termination can leave a partial final line
```

> The last line can be cut in the middle, if the job was killed. Skip only that line.

> **Say in the viva:** “The agent separates two kinds of errors. If the network fails, it tries again. If the server says no, it stops, because trying again cannot help.”

---

## 8. The big picture of the deployment

`Browser` → `Vercel (website)` → `Render (API)` → `TiDB Cloud (database)` `Host's computer (agent)` → `Render (API)`

| Part | Where it runs | Why there |
| --- | --- | --- |
| Website (React) | [Vercel](https://tensorgrid-ten.vercel.app) | After the build, it is only files. Vercel sends them fast and gives HTTPS. |
| API (FastAPI) | [Render](https://tensorgrid-api.onrender.com/health), Singapore, free plan | Python must run all the time, because my background check is a thread in the same program. |
| Database | TiDB Cloud | It works like MySQL, is online, and the whole team shares it. |
| Worker agent | The host's own computer | It must be beside the GPU. We do not deploy it. The host downloads it as a ZIP. |
| Payments | shurjoPay Sandbox | Test money only. |

### What happens when you open the Wallet page

1. The browser gets the website files from Vercel.
2. The page asks for `/api/wallet` on Vercel.
3. Vercel removes `/api` and sends the request to Render.
4. FastAPI checks the token and reads the wallet from TiDB.
5. The answer goes back the same way.

> **Say in the viva:** “The website is on Vercel, the API is on Render, and the database is TiDB Cloud. Vercel sends every /api request to Render, so the browser talks to only one address.”

---

## 9. render.yaml: how the API starts

This file tells Render how to build and run our API.

#### `render.yaml` · lines 1–27 *(written by Shakibul)*

```yaml
services:
  - type: web
    name: tensorgrid-api
    runtime: python
    plan: free
    region: singapore
```

> One web service with Python, on the free plan, in Singapore, which is near us and near the database.

```yaml
# Use the repository root so the host dashboard can package agent/ for download.
buildCommand: python -m pip install -r backend/requirements.txt
```

> **Build:** install the packages from `requirements.txt`. We use the main folder, because the API also packs the `agent` folder into a ZIP for hosts.

```yaml
startCommand: python -m uvicorn main:app --app-dir backend --host 0.0.0.0 --port $PORT --workers 1 --no-access-log
```

> **Start:** run FastAPI with uvicorn. `0.0.0.0` means: accept requests from outside. Render gives the port in `$PORT`. `--workers 1` starts one process, so there is only one background check.

```yaml
healthCheckPath: /health
```

> Render opens this address to see if the API is alive.

```yaml
autoDeployTrigger: "off"
```

> A new push to GitHub does **not** deploy by itself. Somebody must start the deploy in Render.

```yaml
envVars:
  - key: DATABASE_URL
    sync: false
  - key: DB_SSL
    value: "true"
```

> **Settings.** `sync: false` means: the value is secret and not in the file. We type it in the Render website.

```yaml
- key: DEV_LOGIN
  value: "false"
```

> Sign-in without Google is only for local work, so it is off here.

```yaml
- key: GOOGLE_CLIENT_ID
  sync: false
- key: GOOGLE_CLIENT_SECRET
  sync: false
- key: GEMINI_API_KEY
  sync: false
```

> The Google and Gemini keys are secret too.

```yaml
# Hosted browser origin and sandbox return URL. Local Vite uses backend/.env.
- key: FRONTEND_URL
  value: https://tensorgrid-ten.vercel.app
```

> The address of our website. The API allows this website, and shurjoPay sends the user back to it.

> **Say in the viva:** “render.yaml has the build command, the start command, the health check and the names of the settings. The secret values are not in Git. They are only in the Render dashboard.”

---

## 10. vercel.json: how the website finds the API

#### `frontend/vercel.json` · lines 3–21 *(written by Shakibul)*

```json
"framework": "vite",
"build": {
  "env": {
    "VITE_WORKER_API_URL": "https://tensorgrid-api.onrender.com"
  }
},
```

> It is a Vite project. At build time, put Render's address into the page, for the command that a host copies for the agent.

```json
"headers": [
  {
    "source": "/api/:path*",
    "headers": [
      { "key": "Cache-Control", "value": "private, no-store" },
      { "key": "Vercel-CDN-Cache-Control", "value": "no-store" }
    ]
  }
],
```

> Never save API answers in a cache. They are private, for example your balance.

```json
"rewrites": [
  { "source": "/api/:path*", "destination": "https://tensorgrid-api.onrender.com/:path*" },
```

> **Rewrite:** `/api/wallet` on Vercel becomes `/wallet` on Render. The browser does not see this.

```json
  { "source": "/(.*)", "destination": "/index.html" }
]
```

> Every other address gives `index.html`. React then shows the right page. Without this line, a refresh on `/wallet` gives 404. This rule must be **last**.

### The same job on your laptop

#### `frontend/vite.config.js` · lines 12–19 *(written by Shakibul)*

```js
port: FRONTEND_PORT,
strictPort: true,
```

> The local website runs on port 5173.

```js
proxy: {
  '/api': {
    target: `http://127.0.0.1:${BACKEND_PORT}`,
    rewrite: (p) => p.replace(/^\/api/, ''),
  },
},
```

> The same idea as the rewrite: `/api` goes to FastAPI on port 8000. So the React code is the same at home and online.

> **Say in the viva:** “The React code always calls /api. On my laptop Vite forwards it, and online Vercel forwards it. So the same code works in both places, and there is no CORS problem.”

---

## 11. Code that changes when it is online

#### `backend/config.py` · lines 8–18 *(written by Shakibul)*

```python
ON_RENDER = os.getenv("RENDER") == "true"
```

> Render sets `RENDER=true` by itself. So the code knows that it is online.

```python
DEV_LOGIN: bool = not ON_RENDER and os.getenv("DEV_LOGIN", "false").strip().lower() in ("1", "true", "yes", "on")
```

> The easy developer sign-in can **never** work on Render, even if somebody writes `DEV_LOGIN=true` there.

#### `backend/main.py` · lines 19–33 *(written by Shakibul and you and Junaed)*

```python
Base.metadata.create_all(bind=engine)
```

> At the start, make the tables that do not exist yet. It does not add a new column to an old table.

```python
app.add_middleware(
    CORSMiddleware, allow_origins=[FRONTEND_URL] if ON_RENDER else ["*"],
    allow_methods=["*"], allow_headers=["*"],
)
```

> CORS: online, only our own website may call the API from a browser. Locally, every address is allowed.

#### `backend/database.py` · lines 9–27 *(written by Shakibul)*

```python
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Copy .env.example to .env and fill in your "
        "TiDB Cloud connection string."
    )
```

> No database address? Stop at once with a clear message. It is better to fail at the start than later.

```python
_connect_args: dict = {}
if DB_SSL:
    # An SSL context verifies both the hostname and the certificate chain,
    # including when TiDB uses a publicly trusted CA and DB_SSL_CA is unset.
    _connect_args["ssl"] = ssl.create_default_context(cafile=DB_SSL_CA)
```

> Use a safe connection (TLS) to the database and check its certificate.

```python
engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,
    pool_recycle=280,
    echo=False,
)
```

> `pool_pre_ping` tests an old connection before using it. `pool_recycle` makes a new one after 280 seconds. So a closed connection does not give an error to the user.

#### `backend/deps.py` · lines 46–48 *(written by Shakibul)*

```python
# Local and hosted instances can use the same database.
if sess.method == "dev" and not DEV_LOGIN:
    raise HTTPException(status_code=401, detail="Please sign in with Google.")
```

> The laptop and the online API can share one database. This stops a developer session from the laptop from working online.

### What your own features need online

| Feature | What it needs |
| --- | --- |
| F3, F5 | The agent command must have Render's address (`VITE_WORKER_API_URL`, `api.js` line 7). The files of a job go directly to Render. |
| F5 | One API process (`--workers 1`), because the offline check is a thread. |
| F7 | `FRONTEND_URL` must be `https`, or payments are off (`shurjopay.py` lines 23–26). |
| F11 | A real database with row locks (`FOR UPDATE`), so two people cannot book one GPU. |

> **Say in the viva:** “The same code runs on my laptop and online. Only the settings are different, and they come from environment variables.”

---

## 12. How we deploy a new version

| Step | API on Render | Website on Vercel |
| --- | --- | --- |
| 1 | Run the tests on the laptop. | Run `npm run build` to see if it builds. |
| 2 | Push the code to GitHub. | Open the `frontend` folder. |
| 3 | Start the deploy in the Render dashboard. It is not automatic. | Run `npx vercel deploy --prod`. |
| 4 | Render installs the packages and starts uvicorn. | Vercel builds the files and publishes them. |
| 5 | Render opens `/health`. | Open [/api/health](https://tensorgrid-ten.vercel.app/api/health). It tests Vercel and Render together. |

Deploy the API first if the website needs a new API route.

> **I checked the public site on 2 January 2027:** the website and `/api/health` work. The online API has the same 96 addresses and rules as your code. Developer sign-in is off. Another website gets no CORS permission.

> **Who did it:** Shakibul wrote `render.yaml` and `vercel.json` on 19 December. Say this honestly: “Shakibul prepared the deployment files. I can explain them, and I can show what my wallet, rental and telemetry features need from them.”

---

## 13. Weak points: say them before the teacher does

An honest answer with a solution gives a better impression than “everything is perfect”.

| Weak point | What it means | How to make it better |
| --- | --- | --- |
| **The free plan sleeps** | After 15 minutes without requests, Render stops the API. The next request waits about one minute. While a host's agent sends heartbeats, it stays awake. | Use a paid plan. |
| **While it sleeps, the background check does not run** | After the start, it ends the old rentals. The money is still right, because it counts only to the last real GPU report. | Use a paid plan, or a separate worker. |
| **An unexpected error (500)** | The real reason is only in the server log. The page says “The server is not responding”, which is not exact. | Add a global error handler. See the next part. |
| **A mistake inside a React page** | We have no error boundary, so the page can become white. | Add an `ErrorBoundary` component. |
| **`/health` does not test the database** | It only shows that the API runs. | Add `/health/db`. See the next part. |
| **Tests and deploys are started by hand** | Somebody can forget the tests. | Use GitHub Actions to run the tests on each push. |
| **No migration tool** | `create_all` does not add columns. | Use Alembic. |

Sleep time: [Render documentation, “Deploy for Free”](https://render.com/docs/free).

---

## 14. Two changes the teacher may ask for

Both are in `backend/main.py`. With each change, all backend tests pass.

### “Show a clear message for every unexpected error.”

This is a **global error handler**. It catches every error that no other code caught.

**1. backend/main.py · add after line 8**

```diff
  from fastapi.middleware.cors import CORSMiddleware
+ from fastapi.responses import JSONResponse
```

> Import the class for a JSON answer.

**2. backend/main.py · add after line 46**

```diff
  app.include_router(drive_workspaces.router)
+ @app.exception_handler(Exception)
+ def unexpected_error(request, error):
+     return JSONResponse(status_code=500, content={"detail": "Something went wrong on our side. Please try again."})
```

> `Exception` means: every error that we did not expect. The user gets a clear sentence with code 500. The real error still goes to the server log. The page shows the sentence by itself, because `api.js` line 26 reads `detail`.

**Test it:** Write `1 / 0` in the first line of `get_wallet` and open the Wallet page. You see the new message. Then delete `1 / 0`. Other errors, such as 401 and 404, do not change.

### “Make a health check for the database.”

A new address that asks the database a tiny question. `/health` stays as it is, because Render uses it.

**1. backend/main.py · change line 7**

```diff
- from fastapi import FastAPI
+ from fastapi import Depends, FastAPI, HTTPException
```

> `Depends` and `HTTPException` are needed below.

**2. backend/main.py · add after line 8**

```diff
  from fastapi.middleware.cors import CORSMiddleware
+ from sqlalchemy import text
+ from sqlalchemy.exc import SQLAlchemyError
```

> `text` is for a small SQL sentence. `SQLAlchemyError` is every database error.

**3. backend/main.py · change line 11**

```diff
- from database import Base, engine
+ from database import Base, engine, get_db
```

> `get_db` gives a database session.

**4. backend/main.py · add after line 66**

```diff
      return {"status": "ok"}
+ @app.get("/health/db", tags=["meta"])
+ def health_db(db=Depends(get_db)):
+     try:
+         db.execute(text("SELECT 1"))
+     except SQLAlchemyError:
+         raise HTTPException(503, "The database is not reachable.")
+     return {"database": "ok"}
```

> `SELECT 1` is the smallest question. If it works, the database is alive. If not, answer 503: “not available now”.

**Test it:** Open `http://localhost:8000/health/db`: you see `{"database": "ok"}`. I also tested a broken database: it gives 503, and `/health` still gives 200.

---

## 15. Viva questions (18)

Say your answer aloud, then click the question to see this one.

<details>
<summary><b>1. What is the difference between 401 and 403?</b></summary>

401: we do not know who you are, so sign in. 403: we know you, but you have no permission, for example to price another host's node.

</details>

<details>
<summary><b>2. What happens if the internet stops during a booking?</b></summary>

There are two cases. If the request did not arrive, nothing happened. If it arrived, the booking is complete, because we save everything in one commit. The user opens My Rentals to see it.

</details>

<details>
<summary><b>3. What happens if the user clicks twice?</b></summary>

The button is disabled while the request runs. If two requests still arrive, the second one gets 409, because the node is already rented, or because the same `request_id` was used.

</details>

<details>
<summary><b>4. What is a rollback?</b></summary>

It undoes all changes that are not committed. So we never have half a booking.

</details>

<details>
<summary><b>5. Why do you not have try/except in every function?</b></summary>

FastAPI changes an `HTTPException` into a clear answer by itself, and `get_db` always closes the session. I use `try` only where I can do something useful, such as a retry or a better message.

</details>

<details>
<summary><b>6. What if shurjoPay is down?</b></summary>

The user gets 502 with “Try again shortly”. No money is added. If the payment was already made, it stays pending, and “Check payment” asks again.

</details>

<details>
<summary><b>7. What if the host&#x27;s computer loses power?</b></summary>

No heartbeat arrives. After 30 seconds the node is offline, the rental ends as interrupted, the researcher pays only to the last real report, and the rest comes back.

</details>

<details>
<summary><b>8. Why is validation in the page and in the API?</b></summary>

The page helps the user quickly. The API is the real protection, because anyone can call it without the page.

</details>

<details>
<summary><b>9. Where can you see the errors of the online API?</b></summary>

In the Logs page of the Render dashboard. Our background check also writes its errors there.

</details>

<details>
<summary><b>10. Why two services, Vercel and Render?</b></summary>

The website is only files, so Vercel is a good place. The API needs Python that runs all the time, with my background thread, so it is on Render.

</details>

<details>
<summary><b>11. What is an environment variable?</b></summary>

A setting outside the code, for example the database address. So the same code works on my laptop and online, and the secrets are not in Git.

</details>

<details>
<summary><b>12. How do you keep secrets safe?</b></summary>

Locally they are in `backend/.env`, which Git ignores. Online they are in the Render dashboard. In `render.yaml` they have `sync: false`.

</details>

<details>
<summary><b>13. What is CORS, and why do you not have a problem with it?</b></summary>

A browser blocks a page that calls another address without permission. Our page calls its own address, `/api`, and Vercel forwards it. So for the browser it is the same address.

</details>

<details>
<summary><b>14. Why is the first request sometimes slow?</b></summary>

The free plan of Render sleeps after 15 minutes without requests. Waking up takes about one minute.

</details>

<details>
<summary><b>15. Why --workers 1?</b></summary>

The offline check is a thread inside the API. Two processes would run it twice. The database locks would still protect the money, but it is extra work.

</details>

<details>
<summary><b>16. How do you know that the deploy worked?</b></summary>

I open `/api/health` on the website's address. If it says `ok`, then Vercel and Render both work. Then I sign in and open one page, to test the database.

</details>

<details>
<summary><b>17. What is different between local and online?</b></summary>

Local: Vite, port 8000, developer sign-in, often SQLite. Online: Vercel, Render, only Google sign-in, TiDB with TLS.

</details>

<details>
<summary><b>18. Is real money used?</b></summary>

No. It is the shurjoPay **sandbox**. Its address is fixed in `shurjopay.py` line 15, so the code cannot call the real payment system by mistake.

</details>

Made with AI for study before the exam. AI help and outside notes are not allowed in the exam, so move this folder off your laptop first.
