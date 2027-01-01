# Viva: F6 Google Drive Workspaces

[Index](../00%20INDEX.md) · Viva

**What is a workspace?**
One folder in the researcher's Google Drive. We save its Drive id and the marked script and config, not the files.

**How does the connection work?**
OAuth 2.0 with an authorization code. The page sends the user to Google. Google returns a code. The server exchanges the code for tokens. The user's Google password never reaches us.

**What is `state` for?**
A random text that the browser keeps and compares after the return. It stops another site from connecting a foreign account (CSRF).

**Which tokens are there?**
An access token works for about one hour and stays in the server's memory. The refresh token gets new access tokens. Only the refresh token is saved, and it is encrypted (Fernet, `encrypt` in `drive.py`).

**Which rights do you ask for?**
Read access to Drive files, to read the chosen folder, and `drive.file`, which lets the app write only files that it created.

**Does the host get the Google token?**
Never. The worker asks our server, and the server reads from Drive and passes the bytes on.

**Why is there a signature on each file?**
The worker gets a list of files with an HMAC signature for this job, node and file. With another file id, the signature is wrong and the answer is 403. So a worker cannot read the rest of the Drive.

**Where are the results saved?**
In the researcher's Drive under "TensorGrid results / workspace / job-5 name". The table `job_outputs` keeps the Drive id, size and type.

**What happens to the files on the host?**
They are copied into the job's folder, and the folder is deleted when the job ends (F3, Mehedi).

**What if the user removes our access at Google?**
The next call fails, the connection gets the status `expired`, and the page asks to connect again (`_drive_errors`).

**Is there a limit?**
1,000 files and 6 folder levels. Google Docs and Sheets are not copied, because they have no normal file content.

---

Search words: viva f6 google drive oauth refresh token workspace scope signature upload question explain

<!-- made by _build/build.py, edits here are lost -->
