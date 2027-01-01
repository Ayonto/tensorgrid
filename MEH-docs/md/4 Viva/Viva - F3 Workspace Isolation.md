# Viva: F3 Workspace Isolation

[Index](../00%20INDEX.md) · Viva

**What is the goal?**
A stranger's code runs on the host's PC. It must not read or change the host's files.

**How do you isolate a job?**
Three layers. Each job gets its own folder. Every path that the worker uses is checked by `resolve()`. And the job's Python process runs under `guard_boot.py`, which sees each file access and stops the ones that go outside.

**How does the guard see file access?**
Python has audit hooks (`sys.addaudithook`, PEP 578). Python calls our function before it opens a file, lists a folder or starts a program. Our function raises `PermissionError` when the path is outside. A hook cannot be removed again.

**Which paths are refused?**
Absolute paths, paths with "..", and links that lead outside. For links, we follow the link with `realpath` and then compare the real path with the job's folder.

**Why not only check for ".." in the text?**
A link inside the folder can point to `C:\Users` without "..". So the text check alone is not enough.

**What may a job still read?**
Its own folder, the Python installation, and a short list of public system files that libraries need. It can never write there.

**What happens on a blocked attempt?**
The access fails, and the worker reports it to `POST /agent/violations`. The third attempt stops the job.

**Why is the limit checked twice?**
The worker stops the process at once. The server counts in its own database, so the record is also there when the worker stops.

**When is the folder deleted?**
Always at the end, because `JobWorkspace` is a context manager (`with`). `__exit__` also runs after an error or a stop. After a power cut, `cleanup_stale` deletes old folders when the worker starts.

**Why your own delete function and not `shutil.rmtree`?**
`_remove_tree` never follows a link. It deletes the link and not the files behind it.

**Is it perfect?**
No, and we say so in the code. The guard covers Python file access. Compiled code that a job brings along could go around it. A production system would add a container or a separate user account.

**Can you show it?**
Yes, without a server: `cd G:\Tensorgrid\agent`, then `python demo_sandbox.py`.

---

Search words: viva f3 sandbox isolation folder path violation audit hook security host files question explain

<!-- made by _build/build.py, edits here are lost -->
