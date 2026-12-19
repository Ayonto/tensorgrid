"""F6 · Google Drive workspaces. Google is never called: a fake Drive stands in."""
import pytest
import requests

import config
import drive
from models import DriveConnection, Job, JobOutput, Node, Rental

FOLDER = drive.FOLDER
REAL_DRIVE, REAL_EXCHANGE = drive.Drive, drive.exchange_code


class FakeDrive(drive.Drive):
    """An in-memory Drive. walk() and folder_path() are the real ones (they call children/get)."""
    items: dict = {}
    uploads: list = []

    def __init__(self, conn, access_token=None, expires_in=3600):
        self.conn = conn

    def about(self):
        return {"email": "researcher@gmail.com", "name": "Researcher"}

    def get(self, file_id, fields=""):
        if file_id not in self.items:
            raise drive.DriveError(404, "That item was not found in Google Drive.")
        return {k: v for k, v in self.items[file_id].items() if k != "data"}

    def children(self, folder_id, folders_only=False):
        return [{"id": i, **{k: v for k, v in it.items() if k != "data"}} for i, it in self.items.items()
                if folder_id in it.get("parents", []) and (not folders_only or it["mimeType"] == FOLDER)]

    def download(self, file_id):
        data = self.get(file_id) and self.items[file_id]["data"]

        class R:
            def iter_content(self, n):
                yield data
        return R()

    def find_or_create_folder(self, name, parent_id):
        parent = parent_id or "root"
        for i, it in self.items.items():
            if it["name"] == name and parent in it.get("parents", []) and it["mimeType"] == FOLDER:
                return i
        new = f"made{len(self.items)}"
        self.items[new] = {"id": new, "name": name, "mimeType": FOLDER, "parents": [parent]}
        return new

    def upload(self, name, parent_id, data):
        new = f"up{len(self.items)}"
        self.items[new] = {"id": new, "name": name, "mimeType": "application/octet-stream",
                           "parents": [parent_id], "data": data}
        self.uploads.append((name, parent_id, data))
        return {"id": new, "webViewLink": f"https://drive.google.com/file/d/{new}/view"}


def tree():
    def f(i, name, parent, mime="text/plain", data=b"", size=None):
        return i, {"id": i, "name": name, "mimeType": mime, "parents": [parent], "data": data,
                   "size": str(size if size is not None else len(data))}
    return dict([
        ("root", {"id": "root", "name": "My Drive", "mimeType": FOLDER, "parents": []}),
        ("research", {"id": "research", "name": "research", "mimeType": FOLDER, "parents": ["root"]}),
        ("proj", {"id": "proj", "name": "resnet", "mimeType": FOLDER, "parents": ["research"]}),
        ("data", {"id": "data", "name": "data", "mimeType": FOLDER, "parents": ["proj"]}),
        f("train", "train.py", "proj", data=b"print('training')\n"),
        f("cfg", "config.yaml", "proj", data=b"epochs: 3\n"),
        f("csv", "train.csv", "data", data=b"a,b\n1,2\n"),
        f("doc", "Notes", "proj", mime="application/vnd.google-apps.document", size=0),
    ])


@pytest.fixture(autouse=True)
def fake_google(monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_CLIENT_SECRET", "test-secret")
    FakeDrive.items, FakeDrive.uploads = tree(), []
    monkeypatch.setattr(drive, "Drive", FakeDrive)
    revoked = []
    monkeypatch.setattr(drive, "revoke", revoked.append)
    monkeypatch.setattr(drive, "exchange_code", lambda code, uri: {
        "refresh_token": f"refresh-{code}", "access_token": "access", "expires_in": 3599,
        "scope": " ".join(drive.SCOPES)})
    drive._tokens.clear()
    return revoked


@pytest.fixture
def researcher(make_user, login):
    uid = make_user("researcher@x.com")
    return {"id": uid, "h": login(uid)}


@pytest.fixture
def connected(client, researcher):
    r = client.post("/drive/connect", json={"code": "abc", "redirect_uri": "http://localhost:5173/drive/callback"},
                    headers=researcher["h"])
    assert r.status_code == 200, r.text
    return researcher


@pytest.fixture
def workspace(client, connected):
    r = client.post("/workspaces", json={"folder_id": "proj"}, headers=connected["h"])
    assert r.status_code == 201, r.text
    return r.json()


# ── connecting Drive ──
def test_unavailable_without_client_secret(client, researcher, monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_CLIENT_SECRET", "")
    assert client.get("/drive/status", headers=researcher["h"]).json()["available"] is False
    r = client.get("/drive/auth-url?redirect_uri=http://localhost:5173/drive/callback", headers=researcher["h"])
    assert r.status_code == 503


def test_auth_url_asks_for_offline_drive_access(client, researcher):
    r = client.get("/drive/auth-url?redirect_uri=http://localhost:5371/drive/callback", headers=researcher["h"])
    assert r.status_code == 200
    url, state = r.json()["url"], r.json()["state"]
    assert url.startswith(drive.AUTH_URL) and "access_type=offline" in url and "prompt=consent" in url
    assert "drive.readonly" in url and "drive.file" in url and f"state={state}" in url
    assert "localhost%3A5371%2Fdrive%2Fcallback" in url
    bad = client.get("/drive/auth-url?redirect_uri=http://evil.com/steal", headers=researcher["h"])
    assert bad.status_code == 422


def test_connect_stores_refresh_token_encrypted(client, db, connected):
    status = client.get("/drive/status", headers=connected["h"]).json()
    assert status["connected"] is True and status["google_email"] == "researcher@gmail.com"
    conn = db.query(DriveConnection).one()
    assert "refresh-abc" not in conn.refresh_token_enc
    assert drive.decrypt(conn.refresh_token_enc) == "refresh-abc"


def test_connect_refuses_when_drive_scope_not_granted(client, researcher, monkeypatch):
    monkeypatch.setattr(drive, "exchange_code", REAL_EXCHANGE)      # the real exchange_code …

    class Resp:                                 # … with Google granting sign-in scopes only
        status_code, headers = 200, {"content-type": "application/json; charset=utf-8"}

        def json(self):
            return {"access_token": "a", "refresh_token": "r", "scope": "openid email"}
    monkeypatch.setattr(requests, "post", lambda *a, **k: Resp())
    r = client.post("/drive/connect", json={"code": "x", "redirect_uri": "http://localhost:5173/drive/callback"},
                    headers=researcher["h"])
    assert r.status_code == 400 and "not granted" in r.json()["detail"]


def test_disconnect_revokes_and_forgets(client, db, connected, fake_google):
    r = client.delete("/drive/connection", headers=connected["h"])
    assert r.json()["connected"] is False
    assert fake_google == ["refresh-abc"] and db.query(DriveConnection).count() == 0


class ExpiringDrive(FakeDrive):
    def children(self, folder_id, folders_only=False):
        raise drive.DriveExpired()


def test_expired_access_is_reported_and_flagged(client, db, connected, monkeypatch):
    monkeypatch.setattr(drive, "Drive", ExpiringDrive)
    r = client.get("/drive/folders", headers=connected["h"])
    assert r.status_code == 409 and "Connect Google Drive again" in r.json()["detail"]
    assert client.get("/drive/status", headers=connected["h"]).json()["expired"] is True


def test_refresh_token_rejected_by_google_means_expired(client, db, connected, monkeypatch):
    monkeypatch.setattr(drive, "Drive", REAL_DRIVE)                 # real token refresh …

    class Resp:                                                     # … which Google refuses
        status_code, headers = 400, {"content-type": "application/json"}

        def json(self):
            return {"error": "invalid_grant"}
    monkeypatch.setattr(requests, "post", lambda *a, **k: Resp())
    r = client.get("/drive/folders", headers=connected["h"])
    assert r.status_code == 409
    db.expire_all()
    assert db.query(DriveConnection).one().status == "expired"


# ── workspaces ──
def test_browse_folders(client, connected):
    root = client.get("/drive/folders", headers=connected["h"]).json()
    assert root["path"] == [{"id": "root", "name": "My Drive"}]
    assert root["folders"] == [{"id": "research", "name": "research"}]
    inner = client.get("/drive/folders?parent=research", headers=connected["h"]).json()
    assert [p["name"] for p in inner["path"]] == ["My Drive", "research"]
    assert inner["folders"][0]["name"] == "resnet"


def test_create_workspace(client, connected, workspace):
    assert workspace["name"] == "resnet" and workspace["drive_folder_path"] == "My Drive / research / resnet"
    again = client.post("/workspaces", json={"folder_id": "proj"}, headers=connected["h"])
    assert again.status_code == 409
    assert client.post("/workspaces", json={"folder_id": "train"}, headers=connected["h"]).status_code == 422
    assert client.post("/workspaces", json={"folder_id": "root"}, headers=connected["h"]).status_code == 422
    assert client.post("/workspaces", json={"folder_id": "nope"}, headers=connected["h"]).status_code == 404


def test_workspace_needs_drive(client, researcher):
    r = client.post("/workspaces", json={"folder_id": "proj"}, headers=researcher["h"])
    assert r.status_code == 409 and r.json()["detail"] == "Connect Google Drive first."


def test_workspace_files_are_listed_recursively(client, connected, workspace):
    body = client.get(f"/workspaces/{workspace['id']}", headers=connected["h"]).json()
    files = {f["path"]: f for f in body["files"]}
    assert set(files) == {"train.py", "config.yaml", "data/train.csv", "Notes"}
    assert files["Notes"]["copyable"] is False and files["train.py"]["copyable"] is True


def test_mark_script_and_config(client, connected, workspace):
    url, h = f"/workspaces/{workspace['id']}/marks", connected["h"]
    r = client.put(url, json={"script_file_id": "train", "config_file_id": "cfg"}, headers=h)
    assert r.status_code == 200
    assert r.json()["script"]["path"] == "train.py" and r.json()["config"]["path"] == "config.yaml"
    assert client.put(url, json={"script_file_id": "cfg"}, headers=h).status_code == 422      # not a .py
    assert client.put(url, json={"config_file_id": "train"}, headers=h).status_code == 422    # not a config type
    assert client.put(url, json={"script_file_id": "zzz"}, headers=h).status_code == 404
    cleared = client.put(url, json={"config_file_id": None}, headers=h).json()
    assert cleared["config"] is None and cleared["script"]["path"] == "train.py"


def test_workspaces_are_private(client, make_user, login, workspace):
    other = login(make_user("other@x.com"))
    assert client.get(f"/workspaces/{workspace['id']}", headers=other).status_code == 404
    assert client.get("/workspaces", headers=other).json() == []


# ── worker agent: copying files in, saving results out ──
@pytest.fixture
def running_job(db, connected, workspace):
    node = Node(host_id=connected["id"], gpu_model="RTX 4090", vram_gb=24, cpu_model="Ryzen", cpu_cores=8,
                system_ram_gb=32, python_versions=["3.11"], hourly_rate=95, status="busy",
                agent_api_key="tg_live_node")
    other = Node(host_id=connected["id"], gpu_model="RTX 3060", vram_gb=12, cpu_model="i5", cpu_cores=6,
                 system_ram_gb=16, python_versions=["3.11"], hourly_rate=30, status="online",
                 agent_api_key="tg_live_other")
    db.add_all([node, other])
    db.flush()
    rental = Rental(node_id=node.id, renter_id=connected["id"], hours=1, locked_rate=95, max_cost=95, status="active")
    db.add(rental)
    db.flush()
    job = Job(rental_id=rental.id, user_id=connected["id"], name="resnet-run", entry_command="python train.py",
              workspace_drive_folder="proj", status="running")
    db.add(job)
    db.commit()
    return {"id": job.id, "key": {"X-Agent-Key": "tg_live_node"}, "other": {"X-Agent-Key": "tg_live_other"}}


def test_reconnected_agent_can_only_deliver_one_checkpoint(client, db, connected, running_job):
    from models import JobRun
    jid, key = running_job["id"], running_job["key"]
    db.add(JobRun(job_id=jid))
    db.get(Job, jid).status = "interrupted"
    db.commit()
    path = f"/agent/jobs/{jid}"
    url = path + "/outputs?recovery=true&path="
    checkpoint = url + "checkpoints/recovered/model.pt"
    assert client.get(path + "/files", headers=key).status_code == 404
    assert client.post(checkpoint, headers=running_job["other"], content=b"x").status_code == 404
    assert client.post(url + "outputs/model", headers=key, content=b"x").status_code == 422
    assert client.post(checkpoint, headers=key, content=b"").status_code == 422
    result = client.post(checkpoint, headers=key, content=b"model")
    assert result.status_code == 201, result.text
    assert client.post(checkpoint, headers=key, content=b"other").status_code == 410
    assert db.query(JobOutput).filter_by(job_id=jid).one().size_bytes == 5
    assert len(FakeDrive.uploads) == 1
    FakeDrive.items[db.get(JobOutput, result.json()["id"]).drive_file_id]["size"] = "5"
    assert client.get(f"/jobs/{jid}/recovery", headers=connected["h"]).json()["checkpoint_id"] == result.json()["id"]


def test_agent_gets_signed_file_list(client, running_job):
    r = client.get(f"/agent/jobs/{running_job['id']}/files", headers=running_job["key"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert {f["path"] for f in body["files"]} == {"train.py", "config.yaml", "data/train.csv"}
    assert body["skipped"] == ["Notes"]
    f = next(f for f in body["files"] if f["path"] == "data/train.csv")
    got = client.get(f"/agent/jobs/{running_job['id']}/files/{f['id']}?signature={f['signature']}",
                     headers=running_job["key"])
    assert got.status_code == 200 and got.content == b"a,b\n1,2\n"


def test_agent_file_access_is_limited(client, db, running_job):
    jid = running_job["id"]
    files = client.get(f"/agent/jobs/{jid}/files", headers=running_job["key"]).json()["files"]
    sig = files[0]["signature"]
    # a signature for one file does not open another
    other_id = next(f["id"] for f in files if f["signature"] != sig)
    assert client.get(f"/agent/jobs/{jid}/files/{other_id}?signature={sig}",
                      headers=running_job["key"]).status_code == 403
    # another node's agent cannot read this job
    assert client.get(f"/agent/jobs/{jid}/files", headers=running_job["other"]).status_code == 404
    # nor can anyone once the job has ended
    db.get(Job, jid).status = "completed"
    db.commit()
    assert client.get(f"/agent/jobs/{jid}/files", headers=running_job["key"]).status_code == 404


def test_agent_uploads_results_to_drive(client, db, connected, running_job):
    jid = running_job["id"]
    r = client.post(f"/agent/jobs/{jid}/outputs?path=outputs/metrics/model.txt", content=b"weights",
                    headers=running_job["key"])
    assert r.status_code == 201, r.text
    assert r.json()["kind"] == "output" and r.json()["path"] == "outputs/metrics/model.txt"
    ck = client.post(f"/agent/jobs/{jid}/outputs?path=checkpoints/epoch1.pt", content=b"ckpt",
                     headers=running_job["key"])
    assert ck.json()["kind"] == "checkpoint"
    # saved under TensorGrid results / <workspace> / job-<id> <name> / outputs / metrics
    name, parent, data = FakeDrive.uploads[0]
    chain = []
    while parent != "root":
        chain.insert(0, FakeDrive.items[parent]["name"])
        parent = FakeDrive.items[parent]["parents"][0]
    assert chain == ["TensorGrid results", "resnet", f"job-{jid} resnet-run", "outputs", "metrics"]
    assert (name, data) == ("model.txt", b"weights")
    assert db.query(JobOutput).count() == 2

    results = client.get("/workspaces/1/results", headers=connected["h"]).json()
    assert results[0]["job"]["name"] == "resnet-run" and len(results[0]["files"]) == 2
    out_id = next(f["id"] for f in results[0]["files"] if f["kind"] == "output")
    dl = client.get(f"/workspaces/results/{out_id}/download", headers=connected["h"])
    assert dl.status_code == 200 and dl.content == b"weights"
    assert 'filename="model.txt"' in dl.headers["content-disposition"]


@pytest.mark.parametrize("path", ["../secret.txt", "/etc/passwd", "C:/x.txt", "data/train.csv", "outputs/../x.py",
                                  "outputsX/a.txt"])
def test_agent_upload_paths_are_checked(client, running_job, path):
    r = client.post(f"/agent/jobs/{running_job['id']}/outputs?path={path}", content=b"x", headers=running_job["key"])
    assert r.status_code == 422


def test_studio_download_preserves_unicode_filename(client, connected, running_job):
    from urllib.parse import unquote

    name = "ফলাফল ১.csv"
    uploaded = client.post(f"/agent/jobs/{running_job['id']}/outputs", params={"path": f"outputs/{name}"},
                           content=b"metric,value", headers=running_job["key"])
    result = client.get(f"/workspaces/results/{uploaded.json()['id']}/download", headers=connected["h"])
    assert result.content == b"metric,value"
    assert unquote(result.headers["content-disposition"]) == f"attachment; filename*=UTF-8''{name}"


def test_results_download_is_private(client, make_user, login, connected, running_job):
    client.post(f"/agent/jobs/{running_job['id']}/outputs?path=outputs/a.txt", content=b"a", headers=running_job["key"])
    other = login(make_user("other@x.com"))
    assert client.get("/workspaces/results/1/download", headers=other).status_code == 404
