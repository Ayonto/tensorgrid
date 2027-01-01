# How to answer any question

[Index](../00%20INDEX.md) · Start

## The five questions to ask

1. **Does something new have to be saved?** → a new table or column (`backend/models.py`).
2. **Does the server have to check or calculate something?** → an endpoint (`backend/routers/…`) and a schema (`backend/schemas.py`).
3. **Does the user have to see or press something?** → a page (`frontend/src/features/…`).
4. **Who may do it?** → a guard: `get_current_user`, `require_host`, `require_admin`.
5. **How do I prove it works?** → show it in the browser, then refresh the page.

If the data is already on the screen, you usually only change the frontend (sorting, filtering, totals, charts).

## The path of every feature

| Step | File | What you write |
|---|---|---|
| 1. Table | `backend/models.py` | `class Something(Base):` with columns |
| 2. Input check | `backend/schemas.py` | `class SomethingIn(BaseModel):` with limits |
| 3. API | `backend/routers/nodes.py`, `jobs.py` or a new file | `@router.post("/…")` function |
| 4. Call the API | page `.jsx` | `await api('/…', { method: 'POST', body })` |
| 5. Show it | page `.jsx` | `{list.map((x) => <tr key={x.id}>…</tr>)}` |

Build in this order and test after each step: 1–3 in http://localhost:8000/docs, then 4–5 in the browser.

## Words in the question → recipe

| The question says | Recipe |
|---|---|
| filter, search, only show | [Add a number filter (minimum system RAM)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20number%20filter%20minimum%20system%20RAM.md), [Add a dropdown filter (Python version)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20dropdown%20filter%20Python%20version.md), [Add an on/off filter (verified GPUs only), frontend only](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20an%20on%20or%20off%20filter%20verified%20GPUs%20only%20frontend%20only.md), [Make the search box also search CPU and host name](../5%20F1%20Marketplace%20and%20Nodes/F1%20Make%20the%20search%20box%20also%20search%20CPU%20and%20host%20name.md) |
| sort, order | [Add new sort options (RAM, newest, most reliable)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20new%20sort%20options%20RAM%20newest%20most%20reliable.md), [Sort jobs and filter them by date](../7%20F8%20Job%20Submission/F8%20Sort%20jobs%20and%20filter%20them%20by%20date.md), [Sort the whole queue (by name, or reverse)](../10%20Job%20Queue%20%28Junaed%2C%20SRS%202%29/Queue%20Sort%20the%20whole%20queue%20by%20name%20or%20reverse.md) |
| pages, limit | [Add pages (Previous / Next) to the marketplace](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20pages%20Previous%20or%20Next%20to%20the%20marketplace.md), [Add limit and offset to the API (backend paging)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20limit%20and%20offset%20to%20the%20API%20backend%20paging.md) |
| add a field, store, save | [Add a new field to a GPU (Location), new column](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md), [Add a new field to a GPU without changing the old table](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20new%20field%20to%20a%20GPU%20without%20changing%20the%20old%20table.md), [Add a field to the New job form (Description), new column](../7%20F8%20Job%20Submission/F8%20Add%20a%20field%20to%20the%20New%20job%20form%20Description%20new%20column.md), [Add a private note to a job (new table)](../7%20F8%20Job%20Submission/F8%20Add%20a%20private%20note%20to%20a%20job%20new%20table.md) |
| like, bookmark, rate | [Save favourite GPUs (new table, API and button)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Save%20favourite%20GPUs%20new%20table%20API%20and%20button.md), [Add ratings and reviews for a GPU](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20ratings%20and%20reviews%20for%20a%20GPU.md) |
| count, average, total, statistics | [Show marketplace statistics (count, average, cheapest)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Show%20marketplace%20statistics%20count%20average%20cheapest.md), [Show job counts (running, completed, failed)](../7%20F8%20Job%20Submission/F8%20Show%20job%20counts%20running%20completed%20failed.md) |
| chart, graph | [Draw the training-loss curve automatically](../8%20F9%20Training%20Studio/F9%20Draw%20the%20training-loss%20curve%20automatically.md), [Draw a bar chart without a library](../9%20Any%20feature/Draw%20a%20bar%20chart%20without%20a%20library.md), [Draw GPU temperature and usage over time](../8%20F9%20Training%20Studio/F9%20Draw%20GPU%20temperature%20and%20usage%20over%20time.md) |
| edit, rename | [Rename a job (PATCH endpoint and button)](../7%20F8%20Job%20Submission/F8%20Rename%20a%20job%20PATCH%20endpoint%20and%20button.md) |
| delete | [Allow deleting finished jobs from the history](../7%20F8%20Job%20Submission/F8%20Allow%20deleting%20finished%20jobs%20from%20the%20history.md), [Delete all drafts with one button](../7%20F8%20Job%20Submission/F8%20Delete%20all%20drafts%20with%20one%20button.md), [Remove all waiting jobs (Clear queue)](../10%20Job%20Queue%20%28Junaed%2C%20SRS%202%29/Queue%20Remove%20all%20waiting%20jobs%20Clear%20queue.md) |
| limit, rule, not allowed, validate | [Add a rule between two fields (RAM must be at least VRAM)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20rule%20between%20two%20fields%20RAM%20must%20be%20at%20least%20VRAM.md), [Change a validation limit (minimum hourly rate ৳10)](../5%20F1%20Marketplace%20and%20Nodes/F1%20Change%20a%20validation%20limit%20minimum%20hourly%20rate%20%E0%A7%B310.md), [Limit how many nodes a host can register](../5%20F1%20Marketplace%20and%20Nodes/F1%20Limit%20how%20many%20nodes%20a%20host%20can%20register.md), [Do not allow two open jobs with the same name](../7%20F8%20Job%20Submission/F8%20Do%20not%20allow%20two%20open%20jobs%20with%20the%20same%20name.md), [Limit the number of waiting jobs](../10%20Job%20Queue%20%28Junaed%2C%20SRS%202%29/Queue%20Limit%20the%20number%20of%20waiting%20jobs.md) |
| only admin, role | [Add an admin-only page that lists every job](../9%20Any%20feature/Add%20an%20admin-only%20page%20that%20lists%20every%20job.md) |
| export, download | [Export a table to CSV (Excel)](../7%20F8%20Job%20Submission/F8%20Export%20a%20table%20to%20CSV%20Excel.md) |
| warning, notification | [Warn when the GPU is too hot](../8%20F9%20Training%20Studio/F9%20Warn%20when%20the%20GPU%20is%20too%20hot.md), [Warn when the rental is almost over](../8%20F9%20Training%20Studio/F9%20Warn%20when%20the%20rental%20is%20almost%20over.md), [Tell the user when the job finishes](../8%20F9%20Training%20Studio/F9%20Tell%20the%20user%20when%20the%20job%20finishes.md) |
| new page, new tab | [Add a new page with a tab in the top bar](../9%20Any%20feature/Add%20a%20new%20page%20with%20a%20tab%20in%20the%20top%20bar.md) |
| complete new feature | [Build a complete feature (table, API and page): create, read, update, delete](../9%20Any%20feature/Build%20a%20complete%20feature%20table%20API%20and%20page%20-%20create%20read%20update%20delete.md) |

## If you get stuck

Make the smallest version first: show a fixed text, then real data, then the button, then the checks. A small change that works is worth more than a large one that is broken. Save your work with Git before each new task: [Save and undo changes with Git](../1%20Start/Save%20and%20undo%20changes%20with%20Git.md).

---

Search words: unknown question plan steps layers think approach

<!-- made by _build/build.py, edits here are lost -->
