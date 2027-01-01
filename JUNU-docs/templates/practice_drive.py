"""The normal backend, but with a pretend Google Drive. For practice only, nothing is sent to Google.

    cd G:\\Tensorgrid\\backend
    $env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
    python -m uvicorn practice_drive:app --app-dir ..\\JUNU-docs\\templates --reload --port 8000

Uploads are kept in memory and disappear when the backend restarts.
"""
import os
import sys

sys.path.insert(0, os.getcwd())

from database import SessionLocal, engine  # noqa: E402

if engine.dialect.name != "sqlite":
    sys.exit("STOPPED: this terminal points at the hosted database. Use the normal command: python -m uvicorn main:app --reload")

import config  # noqa: E402
import drive  # noqa: E402
from models import JobOutput  # noqa: E402

FOLDER = drive.FOLDER
config.GOOGLE_CLIENT_SECRET = config.GOOGLE_CLIENT_SECRET or "practice"
config.GOOGLE_CLIENT_ID = config.GOOGLE_CLIENT_ID or "practice"


def _item(id, name, parent, text=None, kind=None):
    data = (text or "").encode()
    return id, {"id": id, "name": name, "mimeType": kind or ("text/plain" if text is not None else FOLDER),
                "parents": [parent] if parent else [], "size": str(len(data)), "data": data,
                "modifiedTime": "2026-12-20T08:00:00Z"}


ITEMS = dict([
    _item("root", "My Drive", None),
    _item("research", "research", "root"),
    _item("practice-folder", "resnet", "research"),
    _item("f-train", "train.py", "practice-folder", "print('Epoch 1/3 loss=0.9')\n"),
    _item("f-eval", "evaluate.py", "practice-folder", "print('accuracy=0.91')\n"),
    _item("f-req", "requirements.txt", "practice-folder", "numpy\n"),
    _item("f-cfg", "config.yaml", "practice-folder", "epochs: 3\nbatch_size: 64\n"),
    _item("f-notes", "Notes", "practice-folder", "", drive.GOOGLE_APPS + "document"),
    _item("f-data", "data", "practice-folder"),
    _item("f-csv", "train.csv", "f-data", "x,y\n1,2\n"),
    _item("yolo", "yolo", "research"),
    _item("y-train", "train.py", "yolo", "print('yolo')\n"),
    _item("empty", "empty-project", "root"),
])


class PracticeDrive(drive.Drive):
    """walk() and folder_path() are the real functions. They only call the small ones below."""

    def __init__(self, conn, access_token=None, expires_in=3600):
        self.conn = conn

    def about(self):
        return {"email": "practice@example.com", "name": "Practice"}

    def get(self, file_id, fields=""):
        if file_id in ITEMS:
            return {k: v for k, v in ITEMS[file_id].items() if k != "data"}
        db = SessionLocal()
        try:
            saved = db.query(JobOutput).filter_by(drive_file_id=file_id).first()
        finally:
            db.close()
        if not saved:
            raise drive.DriveError(404, "That item was not found in Google Drive.")
        return {"id": file_id, "name": saved.path.split("/")[-1], "size": str(saved.size_bytes)}

    def children(self, folder_id, folders_only=False):
        return [{k: v for k, v in i.items() if k != "data"} for i in ITEMS.values()
                if folder_id in i["parents"] and (not folders_only or i["mimeType"] == FOLDER)]

    def download(self, file_id):
        self.get(file_id)
        data = ITEMS[file_id]["data"] if file_id in ITEMS else b"practice file\n"

        class Answer:
            def iter_content(self, size):
                yield data
        return Answer()

    def find_or_create_folder(self, name, parent_id):
        parent = parent_id or "root"
        for i in ITEMS.values():
            if i["name"] == name and parent in i["parents"] and i["mimeType"] == FOLDER:
                return i["id"]
        id, item = _item(f"made{len(ITEMS)}", name, parent)
        ITEMS[id] = item
        return id

    def upload(self, name, parent_id, data):
        data = data if isinstance(data, bytes) else data.read()
        id, item = _item(f"up{len(ITEMS)}", name, parent_id, "x")
        ITEMS[id] = {**item, "data": data, "size": str(len(data))}
        return {"id": id, "webViewLink": "https://drive.google.com/"}


drive.Drive = PracticeDrive
drive.auth_url = lambda redirect_uri, state, hint=None: f"{redirect_uri}?code=practice&state={state}"
drive.exchange_code = lambda code, uri: {"refresh_token": "practice", "access_token": "practice", "expires_in": 3599,
                                         "scope": " ".join(drive.SCOPES)}
drive.revoke = lambda token: None

from main import app  # noqa: E402,F401
