# Common errors and how to fix them

[Index](../00%20INDEX.md) · Start

## Backend terminal

| Message | Reason and fix |
|---|---|
| `IndentationError`, `unexpected indent` | Wrong spaces at the start of a line. Use 4 spaces for each level. |
| `NameError: name 'X' is not defined` | The import is missing. Add X to `from models import …` or `from schemas import …`. |
| `ImportError: cannot import name 'X'` | The name is written differently, or the class is not saved yet. |
| `Unknown column 'nodes.location'` / `no such column` | The column is in `models.py` but not in the real table. Run `add_column.py`: [Add a new field to a GPU (Location), new column](../5%20F1%20Marketplace%20and%20Nodes/F1%20Add%20a%20new%20field%20to%20a%20GPU%20Location%20new%20column.md). |
| `no such table` / `Table … doesn't exist` | Restart the backend. `create_all` makes new tables at start. |
| `address already in use` | The backend is already running in another terminal. |
| `DATABASE_URL is not set` | You are not using `.env`. See [Run the project locally](../1%20Start/Run%20the%20project%20locally.md). |
| `ModuleNotFoundError: No module named 'config'` | You are in the wrong folder. `cd G:\Tensorgrid\backend`. |
| `database is locked` (practice) | Two programs write at once. Try again. |

## Status codes in the browser

| Code | Meaning | Look at |
|---|---|---|
| 401 | not signed in | sign in again |
| 403 | signed in, but not allowed | `require_host`, `require_admin` |
| 404 | wrong address, wrong id, or not yours | spelling of the path; was the router included in `main.py`? |
| 405 | the path exists, but not for this method | `GET` or `POST`? |
| 409 | a rule of the program says no | the message explains it |
| 422 | wrong input | the message names the field; also happens when `/nodes/stats` is **below** `/nodes/{node_id}` |
| 500 | the Python code crashed | the last lines in the backend terminal |
| 502, "The server is not responding" | the backend is not running | Terminal 1 |

## Frontend

Press `F12` → **Console**. Read the first red line.

| Message | Reason and fix |
|---|---|
| white page | a JavaScript error, see the Console |
| `X is not defined` | the import is missing at the top of the file |
| `Cannot read properties of null (reading 'map')` | The data has not arrived yet. Write `data?.map(…)` or `(data \|\| []).map(…)`. |
| `Objects are not valid as a React child` | You put an object into the page. Show one field: `{user.full_name}`. |
| `Rendered more hooks than during the previous render` | `useState` is below an `if (…) return`. Move it to the top of the component. |
| `Each child in a list should have a unique "key"` | Add `key={item.id}` to the first tag inside `map`. |
| `Adjacent JSX elements must be wrapped` | Return one parent. Put `<>` and `</>` around them. |
| `Unexpected token` | A bracket, brace or comma is missing near that line. |
| typing in a box does nothing | `onChange` is missing or writes another key |
| button does nothing | Write `onClick={save}` or `onClick={() => save(id)}`, not `onClick={save(id)}`. |
| a new field is always empty | Add it in `_serialize` **and** in `NodePublic` or `JobOut`. |

Useful: `console.log(data)` in the component prints the value in the Console. `print(value)` in Python prints in the backend terminal.

---

Search words: error fix bug red white page blank not working traceback 404 405 422 500 unknown column module not found

<!-- made by _build/build.py, edits here are lost -->
