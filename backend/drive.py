"""F6 · Google Drive access for workspaces  (Member-3)

Talks to Google with plain HTTPS calls (requests):
  * OAuth authorization-code flow -> a refresh token per researcher, stored
    encrypted (Fernet key derived from GOOGLE_CLIENT_SECRET, which never leaves
    the server).
  * Drive v3: browse folders, list a workspace's files, download a file, create
    folders and upload results.

Scopes: drive.readonly (read the folder the researcher picks) + drive.file
(create the "TensorGrid results" folder and the files the app uploads into it).
"""
import base64
import hashlib
import hmac
import threading
import time
from urllib.parse import urlencode

import requests
from cryptography.fernet import Fernet, InvalidToken

import config

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
API = "https://www.googleapis.com/drive/v3/files"
ABOUT = "https://www.googleapis.com/drive/v3/about"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
SCOPES = ["https://www.googleapis.com/auth/drive.readonly", "https://www.googleapis.com/auth/drive.file"]
FOLDER = "application/vnd.google-apps.folder"
GOOGLE_APPS = "application/vnd.google-apps."     # Docs/Sheets/…: no file bytes to copy
RESULTS_FOLDER = "TensorGrid results"
TIMEOUT = 30
MAX_FILES = 1000
MAX_DEPTH = 6


class DriveError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


class DriveExpired(DriveError):
    def __init__(self):
        super().__init__(409, "Google Drive access has expired or was removed. Connect Google Drive again.")


def unavailable() -> DriveError:
    return DriveError(503, "Google Drive is not available right now.")


def failed() -> DriveError:
    return DriveError(502, "Google Drive did not respond. Try again in a moment.")


def configured() -> bool:
    return bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET)


# ─────────────── secrets ───────────────
def _key(purpose: bytes) -> bytes:
    return hashlib.sha256(b"tensorgrid:" + purpose + b":" + config.GOOGLE_CLIENT_SECRET.encode()).digest()


def encrypt(token: str) -> str:
    return Fernet(base64.urlsafe_b64encode(_key(b"drive-token"))).encrypt(token.encode()).decode()


def decrypt(blob: str) -> str:
    try:
        return Fernet(base64.urlsafe_b64encode(_key(b"drive-token"))).decrypt(blob.encode()).decode()
    except (InvalidToken, ValueError):
        raise DriveExpired()          # secret changed or data damaged: the researcher reconnects


def sign(*parts) -> str:
    """Short-lived proof that the platform handed this file to this job's agent."""
    msg = ":".join(str(p) for p in parts).encode()
    return hmac.new(_key(b"agent-file"), msg, hashlib.sha256).hexdigest()[:40]


def check_signature(signature: str, *parts) -> bool:
    return hmac.compare_digest(signature or "", sign(*parts))


# ─────────────── OAuth ───────────────
def auth_url(redirect_uri: str, state: str, login_hint: str | None = None) -> str:
    if not configured():
        raise unavailable()
    params = {
        "client_id": config.GOOGLE_CLIENT_ID, "redirect_uri": redirect_uri, "response_type": "code",
        "scope": " ".join(SCOPES), "access_type": "offline", "prompt": "consent",
        "include_granted_scopes": "true", "state": state,
    }
    if login_hint:
        params["login_hint"] = login_hint
    return f"{AUTH_URL}?{urlencode(params)}"


def _token_request(data: dict) -> dict:
    try:
        r = requests.post(TOKEN_URL, data={"client_id": config.GOOGLE_CLIENT_ID,
                                           "client_secret": config.GOOGLE_CLIENT_SECRET, **data}, timeout=TIMEOUT)
    except requests.RequestException:
        raise failed()
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if r.status_code == 200:
        return body
    if body.get("error") in ("invalid_grant", "unauthorized_client", "invalid_client"):
        raise DriveExpired() if data.get("grant_type") == "refresh_token" else DriveError(
            400, "Google did not accept the connection. Try connecting again.")
    raise failed()


def exchange_code(code: str, redirect_uri: str) -> dict:
    if not configured():
        raise unavailable()
    tokens = _token_request({"code": code, "redirect_uri": redirect_uri, "grant_type": "authorization_code"})
    granted = set((tokens.get("scope") or "").split())
    if SCOPES[0] not in granted:
        raise DriveError(400, "Google Drive access was not granted. Allow access to Drive files to connect.")
    if not tokens.get("refresh_token"):
        raise DriveError(400, "Google did not return offline access. Try connecting again.")
    return tokens


def revoke(refresh_token: str) -> None:
    try:
        requests.post(REVOKE_URL, data={"token": refresh_token}, timeout=10)
    except requests.RequestException:
        pass        # the local link is removed either way


# ─────────────── one researcher's Drive ───────────────
_tokens: dict[int, tuple[str, float]] = {}          # connection id -> (access token, expires at)
_lock = threading.Lock()


def _q(text: str) -> str:
    return text.replace("\\", "\\\\").replace("'", "\\'")


class Drive:
    def __init__(self, conn, access_token: str | None = None, expires_in: int = 3600):
        self.conn = conn
        if access_token and conn.id is not None:
            with _lock:
                _tokens[conn.id] = (access_token, time.time() + expires_in - 60)
        self._fresh = access_token

    def _access_token(self, force: bool = False) -> str:
        if not configured():
            raise unavailable()
        if self._fresh and not force:
            return self._fresh
        with _lock:
            cached = _tokens.get(self.conn.id)
        if cached and cached[1] > time.time() and not force:
            return cached[0]
        if self.conn.status == "expired":
            raise DriveExpired()
        body = _token_request({"refresh_token": decrypt(self.conn.refresh_token_enc), "grant_type": "refresh_token"})
        token = body["access_token"]
        with _lock:
            _tokens[self.conn.id] = (token, time.time() + int(body.get("expires_in", 3600)) - 60)
        self._fresh = token
        return token

    def _call(self, method: str, url: str, *, stream: bool = False, retry: bool = True, **kw) -> requests.Response:
        headers = {**kw.pop("headers", {}), "Authorization": f"Bearer {self._access_token()}"}
        try:
            timeout = (TIMEOUT, 600) if method == "PUT" else TIMEOUT
            r = requests.request(method, url, headers=headers, timeout=timeout, stream=stream, **kw)
        except requests.RequestException:
            raise failed()
        if r.status_code == 401 and retry:
            if hasattr(kw.get("data"), "seek"):
                kw["data"].seek(0)
            self._fresh = None
            with _lock:
                _tokens.pop(self.conn.id, None)
            self._access_token(force=True)
            return self._call(method, url, stream=stream, retry=False, headers=headers, **kw)
        if r.status_code == 404:
            raise DriveError(404, "That item was not found in Google Drive.")
        if r.status_code == 403:
            raise DriveError(403, "Google Drive refused access to that item.")
        if r.status_code >= 400:
            raise failed()
        return r

    # ── reading ──
    def about(self) -> dict:
        user = self._call("GET", ABOUT, params={"fields": "user(emailAddress,displayName)"}).json().get("user", {})
        return {"email": user.get("emailAddress"), "name": user.get("displayName")}

    def get(self, file_id: str, fields: str = "id,name,mimeType,parents,trashed,size,webViewLink") -> dict:
        return self._call("GET", f"{API}/{file_id}", params={"fields": fields, "supportsAllDrives": "true"}).json()

    def children(self, folder_id: str, folders_only: bool = False) -> list[dict]:
        q = f"'{_q(folder_id)}' in parents and trashed = false"
        if folders_only:
            q += f" and mimeType = '{FOLDER}'"
        items, page = [], None
        while True:
            params = {"q": q, "pageSize": 1000, "orderBy": "folder,name_natural",
                      "fields": "nextPageToken,files(id,name,mimeType,size,modifiedTime)",
                      "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
            if page:
                params["pageToken"] = page
            body = self._call("GET", API, params=params).json()
            items += body.get("files", [])
            page = body.get("nextPageToken")
            if not page or len(items) >= MAX_FILES:
                return items

    def folder_path(self, folder_id: str) -> list[dict]:
        """[{id, name}, …] from "My Drive" down to the folder."""
        path, current = [], folder_id
        for _ in range(12):
            item = self.get(current, "id,name,parents")
            parents = item.get("parents") or []
            path.insert(0, {"id": item["id"], "name": item["name"] if parents else "My Drive"})
            if not parents:
                break
            current = parents[0]
        return path

    def walk(self, folder_id: str) -> tuple[list[dict], bool]:
        """Every file below a folder with its relative path. Returns (files, truncated)."""
        files, queue, truncated = [], [(folder_id, "", 0)], False
        while queue:
            fid, prefix, depth = queue.pop(0)
            for item in self.children(fid):
                path = f"{prefix}{item['name']}"
                if item["mimeType"] == FOLDER:
                    if depth + 1 < MAX_DEPTH:
                        queue.append((item["id"], path + "/", depth + 1))
                    else:
                        truncated = True
                    continue
                files.append({"id": item["id"], "name": item["name"], "path": path, "mime_type": item["mimeType"],
                              "size": int(item.get("size") or 0), "modified_at": item.get("modifiedTime"),
                              "copyable": not item["mimeType"].startswith(GOOGLE_APPS)})
                if len(files) >= MAX_FILES:
                    return files, True
        return files, truncated

    def download(self, file_id: str) -> requests.Response:
        """Streaming response with the file's bytes (iterate with .iter_content)."""
        return self._call("GET", f"{API}/{file_id}", params={"alt": "media", "supportsAllDrives": "true"},
                          stream=True)

    # ── writing (only inside folders the app created) ──
    def find_or_create_folder(self, name: str, parent_id: str | None) -> str:
        parent = parent_id or "root"
        q = (f"'{_q(parent)}' in parents and name = '{_q(name)}' and mimeType = '{FOLDER}' and trashed = false")
        found = self._call("GET", API, params={"q": q, "fields": "files(id)", "pageSize": 1}).json().get("files")
        if found:
            return found[0]["id"]
        meta = {"name": name, "mimeType": FOLDER, "parents": [parent]}
        return self._call("POST", API, params={"fields": "id"}, json=meta).json()["id"]

    def upload(self, name: str, parent_id: str, data) -> dict:
        start = self._call("POST", UPLOAD, params={"uploadType": "resumable", "fields": "id,webViewLink"},
                           json={"name": name, "parents": [parent_id]},
                           headers={"X-Upload-Content-Type": "application/octet-stream"})
        session = start.headers.get("Location")
        if not session:
            raise failed()
        return self._call("PUT", session, data=data,
                          headers={"Content-Type": "application/octet-stream"}).json()
