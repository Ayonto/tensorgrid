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
| filter, search, only show | [Search and filter the blocked accesses](../5%20F3%20Workspace%20Isolation/F3%20Search%20and%20filter%20the%20blocked%20accesses.md), [Show only the last 24 hours or 7 days](../5%20F3%20Workspace%20Isolation/F3%20Show%20only%20the%20last%2024%20hours%20or%207%20days.md), [Filter transactions by date](../7%20F7%20Wallet%20and%20Billing/F7%20Filter%20transactions%20by%20date.md), [Search and sort My rentals](../8%20F11%20Rentals%20and%20Pricing/F11%20Search%20and%20sort%20My%20rentals.md), [Add a number filter (minimum system RAM)](../10%20More%20examples/F1%20Add%20a%20number%20filter%20minimum%20system%20RAM.md) |
| sort, order | [Search and sort My rentals](../8%20F11%20Rentals%20and%20Pricing/F11%20Search%20and%20sort%20My%20rentals.md), [Add new sort options (RAM, newest, most reliable)](../10%20More%20examples/F1%20Add%20new%20sort%20options%20RAM%20newest%20most%20reliable.md) |
| pages, limit | [Add pages (Previous / Next) to the marketplace](../10%20More%20examples/F1%20Add%20pages%20Previous%20or%20Next%20to%20the%20marketplace.md) |
| add a field, store, save | [Let the researcher write a message to the host](../8%20F11%20Rentals%20and%20Pricing/F11%20Let%20the%20researcher%20write%20a%20message%20to%20the%20host.md), [Report a new value from the GPU (power in watts)](../6%20F5%20Worker%20and%20Telemetry/F5%20Report%20a%20new%20value%20from%20the%20GPU%20power%20in%20watts.md), [Add a new field to a GPU (Location), new column](../10%20More%20examples/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md) |
| new table | [Let the host mark an attempt as reviewed (new table)](../5%20F3%20Workspace%20Isolation/F3%20Let%20the%20host%20mark%20an%20attempt%20as%20reviewed%20new%20table.md), [Redeem a voucher code for credit (new table)](../7%20F7%20Wallet%20and%20Billing/F7%20Redeem%20a%20voucher%20code%20for%20credit%20new%20table.md), [Save and show the price history of a node](../8%20F11%20Rentals%20and%20Pricing/F11%20Save%20and%20show%20the%20price%20history%20of%20a%20node.md), [Build a complete feature (table, API and page): create, read, update, delete](../9%20Any%20feature/Build%20a%20complete%20feature%20table%20API%20and%20page%20-%20create%20read%20update%20delete.md) |
| count, average, total, statistics | [Count the attempts by reason (GROUP BY) and draw bars](../5%20F3%20Workspace%20Isolation/F3%20Count%20the%20attempts%20by%20reason%20GROUP%20BY%20and%20draw%20bars.md), [Show average and highest values for the period](../6%20F5%20Worker%20and%20Telemetry/F5%20Show%20average%20and%20highest%20values%20for%20the%20period.md), [Show money in and out per month (GROUP BY and chart)](../7%20F7%20Wallet%20and%20Billing/F7%20Show%20money%20in%20and%20out%20per%20month%20GROUP%20BY%20and%20chart.md) |
| chart, graph | [Add another chart (VRAM) to Telemetry](../6%20F5%20Worker%20and%20Telemetry/F5%20Add%20another%20chart%20VRAM%20to%20Telemetry.md), [Show money in and out per month (GROUP BY and chart)](../7%20F7%20Wallet%20and%20Billing/F7%20Show%20money%20in%20and%20out%20per%20month%20GROUP%20BY%20and%20chart.md), [Draw a bar chart without a library](../9%20Any%20feature/Draw%20a%20bar%20chart%20without%20a%20library.md) |
| price, discount, fee, tax | [Give a discount for long rentals](../8%20F11%20Rentals%20and%20Pricing/F11%20Give%20a%20discount%20for%20long%20rentals.md), [Take a platform fee from the host's earnings](../7%20F7%20Wallet%20and%20Billing/F7%20Take%20a%20platform%20fee%20from%20the%20host%27s%20earnings.md), [Charge at least 10 minutes](../7%20F7%20Wallet%20and%20Billing/F7%20Charge%20at%20least%2010%20minutes.md) |
| limit, rule, not allowed, validate | [Limit how long a rental can be](../8%20F11%20Rentals%20and%20Pricing/F11%20Limit%20how%20long%20a%20rental%20can%20be.md), [Limit how many GPUs one researcher can rent at once](../8%20F11%20Rentals%20and%20Pricing/F11%20Limit%20how%20many%20GPUs%20one%20researcher%20can%20rent%20at%20once.md), [Change the top-up limits and the quick amounts](../7%20F7%20Wallet%20and%20Billing/F7%20Change%20the%20top-up%20limits%20and%20the%20quick%20amounts.md), [Set a monthly spending limit (new table)](../7%20F7%20Wallet%20and%20Billing/F7%20Set%20a%20monthly%20spending%20limit%20new%20table.md), [Change how many blocked attempts stop a job](../5%20F3%20Workspace%20Isolation/F3%20Change%20how%20many%20blocked%20attempts%20stop%20a%20job.md) |
| history, log | [Record every status change (new table)](../6%20F5%20Worker%20and%20Telemetry/F5%20Record%20every%20status%20change%20new%20table.md), [Save and show the price history of a node](../8%20F11%20Rentals%20and%20Pricing/F11%20Save%20and%20show%20the%20price%20history%20of%20a%20node.md), [Show the host all finished rentals and the income](../8%20F11%20Rentals%20and%20Pricing/F11%20Show%20the%20host%20all%20finished%20rentals%20and%20the%20income.md) |
| automatic, after some time | [Cancel requests that nobody answers](../8%20F11%20Rentals%20and%20Pricing/F11%20Cancel%20requests%20that%20nobody%20answers.md), [Change how often nodes report and when they count as offline](../6%20F5%20Worker%20and%20Telemetry/F5%20Change%20how%20often%20nodes%20report%20and%20when%20they%20count%20as%20offline.md) |
| only admin, role | [Add an admin-only page that lists every job](../9%20Any%20feature/Add%20an%20admin-only%20page%20that%20lists%20every%20job.md) |
| export, download, print | [Download the telemetry history as CSV](../6%20F5%20Worker%20and%20Telemetry/F5%20Download%20the%20telemetry%20history%20as%20CSV.md), [Show and print a receipt for a rental](../7%20F7%20Wallet%20and%20Billing/F7%20Show%20and%20print%20a%20receipt%20for%20a%20rental.md) |
| warning, notification | [Warn the host before the temperature limit](../6%20F5%20Worker%20and%20Telemetry/F5%20Warn%20the%20host%20before%20the%20temperature%20limit.md), [Warn when the balance is low](../7%20F7%20Wallet%20and%20Billing/F7%20Warn%20when%20the%20balance%20is%20low.md), [Change when the "ending soon" warning appears](../8%20F11%20Rentals%20and%20Pricing/F11%20Change%20when%20the%20ending%20soon%20warning%20appears.md) |
| new page, new tab | [Add a new page with a tab in the top bar](../9%20Any%20feature/Add%20a%20new%20page%20with%20a%20tab%20in%20the%20top%20bar.md), [Show and print a receipt for a rental](../7%20F7%20Wallet%20and%20Billing/F7%20Show%20and%20print%20a%20receipt%20for%20a%20rental.md) |
| something the worker program does | [Report a new value from the GPU (power in watts)](../6%20F5%20Worker%20and%20Telemetry/F5%20Report%20a%20new%20value%20from%20the%20GPU%20power%20in%20watts.md), [Stop a job that fills the disk (workspace size limit)](../5%20F3%20Workspace%20Isolation/F3%20Stop%20a%20job%20that%20fills%20the%20disk%20workspace%20size%20limit.md) |
| complete new feature | [Build a complete feature (table, API and page): create, read, update, delete](../9%20Any%20feature/Build%20a%20complete%20feature%20table%20API%20and%20page%20-%20create%20read%20update%20delete.md) |

## If you get stuck

Make the smallest version first: show a fixed text, then real data, then the button, then the checks. A small change that works is worth more than a large one that is broken. Save your work with Git before each new task: [Save and undo changes with Git](../1%20Start/Save%20and%20undo%20changes%20with%20Git.md).

---

Search words: unknown question plan steps layers think approach

<!-- made by _build/build.py, edits here are lost -->
