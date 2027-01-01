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
| filter, search, only show | [Search the workspace files and show the total size](../6%20F6%20Google%20Drive%20Workspaces/F6%20Search%20the%20workspace%20files%20and%20show%20the%20total%20size.md), [Show only checkpoints or only outputs](../6%20F6%20Google%20Drive%20Workspaces/F6%20Show%20only%20checkpoints%20or%20only%20outputs.md), [Filter the marketplace by host reliability](../7%20F10%20Reliability%20and%20Recovery/F10%20Filter%20the%20marketplace%20by%20host%20reliability.md), [Filter the verification history by result](../8%20F12%20Hardware%20Verification/F12%20Filter%20the%20verification%20history%20by%20result.md), [Add a number filter (minimum system RAM)](../10%20More%20examples/F1%20Add%20a%20number%20filter%20minimum%20system%20RAM.md) |
| sort, order, priority | [Sort the whole queue (by name, or reverse)](../5%20F2%20Job%20Queue/F2%20Sort%20the%20whole%20queue%20by%20name%20or%20reverse.md), [Reorder the queue with drag and drop](../5%20F2%20Job%20Queue/F2%20Reorder%20the%20queue%20with%20drag%20and%20drop.md), [Add a "To top" button to the queue](../5%20F2%20Job%20Queue/F2%20Add%20a%20To%20top%20button%20to%20the%20queue.md), [Add a "High priority" checkbox that puts a job first](../5%20F2%20Job%20Queue/F2%20Add%20a%20High%20priority%20checkbox%20that%20puts%20a%20job%20first.md), [Add new sort options (RAM, newest, most reliable)](../10%20More%20examples/F1%20Add%20new%20sort%20options%20RAM%20newest%20most%20reliable.md) |
| pages, limit | [Add pages (Previous / Next) to the marketplace](../10%20More%20examples/F1%20Add%20pages%20Previous%20or%20Next%20to%20the%20marketplace.md) |
| add a field, store, save | [Add a description to a workspace (new column)](../6%20F6%20Google%20Drive%20Workspaces/F6%20Add%20a%20description%20to%20a%20workspace%20new%20column.md), [Verify a new specification (operating system)](../8%20F12%20Hardware%20Verification/F12%20Verify%20a%20new%20specification%20operating%20system.md), [Start the queue later (in 30 minutes, in 2 hours)](../5%20F2%20Job%20Queue/F2%20Start%20the%20queue%20later%20in%2030%20minutes%20in%202%20hours.md), [Add a new field to a GPU (Location), new column](../10%20More%20examples/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md) |
| new table | [Add a new field to a GPU without changing the old table](../10%20More%20examples/F1%20Add%20a%20new%20field%20to%20a%20GPU%20without%20changing%20the%20old%20table.md), [Save favourite GPUs (new table, API and button)](../10%20More%20examples/F1%20Save%20favourite%20GPUs%20new%20table%20API%20and%20button.md), [Build a complete feature (table, API and page): create, read, update, delete](../9%20Any%20feature/Build%20a%20complete%20feature%20table%20API%20and%20page%20-%20create%20read%20update%20delete.md) |
| count, average, total, statistics | [Show how many jobs wait and for how long](../5%20F2%20Job%20Queue/F2%20Show%20how%20many%20jobs%20wait%20and%20for%20how%20long.md), [Count verified and mismatched nodes on My Nodes](../8%20F12%20Hardware%20Verification/F12%20Count%20verified%20and%20mismatched%20nodes%20on%20My%20Nodes.md), [Show completed and interrupted sessions per node](../7%20F10%20Reliability%20and%20Recovery/F10%20Show%20completed%20and%20interrupted%20sessions%20per%20node.md) |
| chart, graph | [Draw a bar chart without a library](../9%20Any%20feature/Draw%20a%20bar%20chart%20without%20a%20library.md) |
| edit, rename | [Rename a workspace](../6%20F6%20Google%20Drive%20Workspaces/F6%20Rename%20a%20workspace.md), [Rename a job (PATCH endpoint and button)](../10%20More%20examples/F8%20Rename%20a%20job%20PATCH%20endpoint%20and%20button.md) |
| delete, clear | [Remove all waiting jobs (Clear queue)](../5%20F2%20Job%20Queue/F2%20Remove%20all%20waiting%20jobs%20Clear%20queue.md), [Allow deleting finished jobs from the history](../10%20More%20examples/F8%20Allow%20deleting%20finished%20jobs%20from%20the%20history.md) |
| limit, rule, not allowed, validate | [Limit the number of waiting jobs](../5%20F2%20Job%20Queue/F2%20Limit%20the%20number%20of%20waiting%20jobs.md), [Limit the number of workspaces per user](../6%20F6%20Google%20Drive%20Workspaces/F6%20Limit%20the%20number%20of%20workspaces%20per%20user.md), [Limit how often a job can be resumed](../7%20F10%20Reliability%20and%20Recovery/F10%20Limit%20how%20often%20a%20job%20can%20be%20resumed.md), [Refuse nodes that are too small](../8%20F12%20Hardware%20Verification/F12%20Refuse%20nodes%20that%20are%20too%20small.md), [Add a rule between two fields (RAM must be at least VRAM)](../10%20More%20examples/F1%20Add%20a%20rule%20between%20two%20fields%20RAM%20must%20be%20at%20least%20VRAM.md) |
| change a formula or score | [Show a score only after 5 sessions](../7%20F10%20Reliability%20and%20Recovery/F10%20Show%20a%20score%20only%20after%205%20sessions.md), [Change what counts as "Verified"](../8%20F12%20Hardware%20Verification/F12%20Change%20what%20counts%20as%20Verified.md) |
| history, log | [Add a page with all interrupted jobs and their recovery](../7%20F10%20Reliability%20and%20Recovery/F10%20Add%20a%20page%20with%20all%20interrupted%20jobs%20and%20their%20recovery.md), [Filter the verification history by result](../8%20F12%20Hardware%20Verification/F12%20Filter%20the%20verification%20history%20by%20result.md) |
| later, after some time | [Start the queue later (in 30 minutes, in 2 hours)](../5%20F2%20Job%20Queue/F2%20Start%20the%20queue%20later%20in%2030%20minutes%20in%202%20hours.md), [Change when a node or a job counts as lost](../7%20F10%20Reliability%20and%20Recovery/F10%20Change%20when%20a%20node%20or%20a%20job%20counts%20as%20lost.md) |
| only admin, role | [Add an admin-only page that lists every job](../9%20Any%20feature/Add%20an%20admin-only%20page%20that%20lists%20every%20job.md) |
| export, download | [Download all results of a job as one ZIP](../6%20F6%20Google%20Drive%20Workspaces/F6%20Download%20all%20results%20of%20a%20job%20as%20one%20ZIP.md), [Export a table to CSV (Excel)](../10%20More%20examples/F8%20Export%20a%20table%20to%20CSV%20Excel.md), [Add a start file to the worker ZIP](../8%20F12%20Hardware%20Verification/F12%20Add%20a%20start%20file%20to%20the%20worker%20ZIP.md) |
| warning, notification | [Notify both people when a rental is interrupted](../7%20F10%20Reliability%20and%20Recovery/F10%20Notify%20both%20people%20when%20a%20rental%20is%20interrupted.md), [Count verified and mismatched nodes on My Nodes](../8%20F12%20Hardware%20Verification/F12%20Count%20verified%20and%20mismatched%20nodes%20on%20My%20Nodes.md) |
| new page, new tab | [Add a page with all interrupted jobs and their recovery](../7%20F10%20Reliability%20and%20Recovery/F10%20Add%20a%20page%20with%20all%20interrupted%20jobs%20and%20their%20recovery.md), [Add a new page with a tab in the top bar](../9%20Any%20feature/Add%20a%20new%20page%20with%20a%20tab%20in%20the%20top%20bar.md) |
| something the worker program does | [Verify a new specification (operating system)](../8%20F12%20Hardware%20Verification/F12%20Verify%20a%20new%20specification%20operating%20system.md) |
| complete new feature | [Build a complete feature (table, API and page): create, read, update, delete](../9%20Any%20feature/Build%20a%20complete%20feature%20table%20API%20and%20page%20-%20create%20read%20update%20delete.md) |

## If you get stuck

Make the smallest version first: show a fixed text, then real data, then the button, then the checks. A small change that works is worth more than a large one that is broken. Save your work with Git before each new task: [Save and undo changes with Git](../1%20Start/Save%20and%20undo%20changes%20with%20Git.md).

---

Search words: unknown question plan steps layers think approach

<!-- made by _build/build.py, edits here are lost -->
