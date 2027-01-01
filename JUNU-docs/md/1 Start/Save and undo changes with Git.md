# Save and undo changes with Git

[Index](../00%20INDEX.md) · Start

| I want to… | Command |
|---|---|
| see what I changed | `git status` and `git diff` |
| save a working state | `git add backend frontend` then `git commit -m "Add RAM filter"` |
| undo one file since the last commit | `git restore backend/routers/nodes.py` |
| put all changes aside for now | `git stash` |
| bring them back | `git stash pop` |
| delete a new file | delete it in VS Code |
| check my branch | `git branch --show-current` (it should say `JUNU-docs`) |

`git restore` cannot be undone, so read the file name twice. In VS Code, `Ctrl+Z` also works on any file that is still open.

Commit only `backend` and `frontend`. Never commit `backend/.env`, because it contains passwords.

Undoing code does not undo the database. A new table stays there, empty and harmless. Remove it only if you are sure: [See and change data with SQL](../2%20Map/See%20and%20change%20data%20with%20SQL.md).

---

Search words: git restore undo revert commit stash branch go back mistake

<!-- made by _build/build.py, edits here are lost -->
