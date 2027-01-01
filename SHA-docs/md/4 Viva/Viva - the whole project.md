# Viva: the whole project

[Index](../00%20INDEX.md) · Viva

**What is TensorGrid?**
A marketplace for GPU time. Hosts list their PCs, researchers rent them by the hour and run Python training on them. Files and results stay in the researcher's Google Drive.

**Which technologies do you use?**
React 18 with Vite in the frontend, FastAPI in the backend, SQLAlchemy to talk to the database, and TiDB Cloud, which speaks the MySQL language. The worker on the host's PC is a Python program.

**Is this MVC?**
The same idea in layers: `models.py` is the model, the React pages are the view, and the routers are the controllers.

**How does the frontend talk to the backend?**
With HTTP and JSON (a REST API). In development, Vite sends `/api/...` to port 8000, so the browser sees one address and there is no CORS problem.

**How does sign-in work?**
The user signs in with Google. The server creates a random session token, and the database keeps only its SHA-256 hash. The browser sends the token with each request in the `Authorization` header.

**Authentication or authorization?**
Authentication: who are you (`get_current_user`, 401). Authorization: what may you do (`require_host`, `require_admin`, ownership checks, 403 or 404).

**Why does the API say 404 and not 403 for another person's job?**
So nobody can find out which job ids exist.

**How are you protected against SQL injection?**
SQLAlchemy sends values separately from the SQL text. We never join user input into a query.

**And XSS?**
React shows values as text, not as HTML.

**What happens when two people do something at the same moment?**
The code locks the row (`with_for_update`) before it changes a node, rental or queue, so the second request waits and then sees the new state.

**Why store money as `Numeric` and not `Float`?**
Float cannot store 0.1 exactly. Small errors would add up.

**Why UTC times?**
Servers and users are in different time zones. We store UTC and show local time in the browser.

**The SRS says SSLCommerz. Why do I see shurjoPay?**
The wallet uses the shurjoPay Sandbox in the code. Payments are Mehedi's feature (SRS 7), so Mehedi can explain that choice. Both are test payments with no real money.

**How did three people work together?**
Each feature has its own router and its own frontend folder. `registry.js` finds the folders automatically, so we rarely edit the same file.

---

Search words: viva question explain architecture stack why react fastapi tidb security authentication token cors

<!-- made by _build/build.py, edits here are lost -->
