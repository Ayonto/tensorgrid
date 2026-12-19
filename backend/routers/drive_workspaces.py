"""F6 · Workspace Management & Google Drive Integration  (Member-3)

Researcher side:
  * connect Google Drive (OAuth authorization-code flow, refresh token kept encrypted)
  * pick a Drive folder as a workspace, see its files, mark the training script
    and the config file
  * see and download the checkpoints / outputs their jobs saved to Drive

Worker-agent side (header X-Agent-Key, node must be running the job):
  * list the workspace files and download each one into the job's isolated
    folder (F3) — every file link is signed for that job only
  * upload the job's outputs/ and checkpoints/ to the researcher's Drive under
    "TensorGrid results / <workspace> / job-<id> <name>/"
"""
import re
import secrets
from tempfile import SpooledTemporaryFile
from contextlib import contextmanager
from posixpath import normpath
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

import drive
from billing import begin_write
from database import get_db
from deps import get_agent_node, get_current_user
from models import DriveConnection, Job, JobOutput, JobRecovery, JobRun, Node, Rental, User, Workspace
from schemas import DriveConnect, WorkspaceCreate, WorkspaceMarks

router = APIRouter(tags=["F6 · Drive Workspaces"])

SCRIPT_TYPES = (".py",)
CONFIG_TYPES = (".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".conf")
REDIRECT_PATH = "/drive/callback"


# ─────────────── helpers ───────────────
def _connection(db: Session, user_id: int) -> DriveConnection | None:
    return db.query(DriveConnection).filter(DriveConnection.user_id == user_id).first()


def _require_connection(db: Session, user: User) -> DriveConnection:
    conn = _connection(db, user.id)
    if conn is None:
        raise HTTPException(status_code=409, detail="Connect Google Drive first.")
    if conn.status == "expired":
        raise HTTPException(status_code=409, detail=drive.DriveExpired().message)
    return conn


@contextmanager
def _drive_errors(db: Session, conn: DriveConnection | None = None):
    """Turn Drive failures into API errors; an expired grant flags the connection."""
    try:
        yield
    except drive.DriveError as e:
        if isinstance(e, drive.DriveExpired) and conn is not None:
            db.rollback()
            conn.status = "expired"
            db.commit()
        raise HTTPException(status_code=e.status, detail=e.message)


def _status(conn: DriveConnection | None) -> dict:
    return {
        "available": drive.configured(),
        "connected": conn is not None and conn.status == "connected",
        "expired": conn is not None and conn.status == "expired",
        "google_email": conn.google_email if conn else None,
        "connected_at": conn.connected_at if conn else None,
    }


def _check_redirect(uri: str) -> str:
    if not re.fullmatch(r"https?://[A-Za-z0-9.\-]+(:\d{2,5})?" + re.escape(REDIRECT_PATH), uri):
        raise HTTPException(status_code=422, detail="redirect_uri must be <web app origin>/drive/callback.")
    return uri


def _workspace(db: Session, user: User, workspace_id: int) -> Workspace:
    ws = db.get(Workspace, workspace_id)
    if ws is None or ws.user_id != user.id:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    return ws


def _ws_out(ws: Workspace) -> dict:
    return {
        "id": ws.id, "name": ws.name, "drive_folder_id": ws.drive_folder_id,
        "drive_folder_path": ws.drive_folder_path,
        "drive_link": f"https://drive.google.com/drive/folders/{ws.drive_folder_id}",
        "script": {"file_id": ws.script_file_id, "path": ws.script_path} if ws.script_file_id else None,
        "config": {"file_id": ws.config_file_id, "path": ws.config_path} if ws.config_file_id else None,
        "created_at": ws.created_at, "updated_at": ws.updated_at,
    }


def _ext(path: str) -> str:
    return ("." + path.rsplit(".", 1)[-1].lower()) if "." in path.rsplit("/", 1)[-1] else ""


# ─────────────── connect Google Drive ───────────────
@router.get("/drive/status", summary="Is my Google Drive connected?")
def drive_status(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _status(_connection(db, user.id))


@router.get("/drive/auth-url", summary="Google consent page URL to connect Drive")
def drive_auth_url(redirect_uri: str = Query(..., max_length=300), user: User = Depends(get_current_user)):
    state = secrets.token_urlsafe(24)       # the web app keeps it and checks it on the way back
    with _drive_errors(None):
        return {"url": drive.auth_url(_check_redirect(redirect_uri), state, user.email), "state": state}


@router.post("/drive/connect", summary="Finish connecting Drive with the code Google returned")
def drive_connect(payload: DriveConnect, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    redirect_uri = _check_redirect(payload.redirect_uri)
    with _drive_errors(db):
        tokens = drive.exchange_code(payload.code, redirect_uri)
        conn = _connection(db, user.id)
        old_refresh = None
        if conn is None:
            conn = DriveConnection(user_id=user.id, refresh_token_enc="")
            db.add(conn)
        elif conn.refresh_token_enc:
            try:
                old_refresh = drive.decrypt(conn.refresh_token_enc)
            except drive.DriveError:
                old_refresh = None
        conn.refresh_token_enc = drive.encrypt(tokens["refresh_token"])
        conn.scopes, conn.status = tokens.get("scope"), "connected"
        db.flush()
        me = drive.Drive(conn, tokens.get("access_token"), int(tokens.get("expires_in", 3600))).about()
        conn.google_email = me.get("email")
        db.commit()
    if old_refresh and old_refresh != tokens["refresh_token"]:
        drive.revoke(old_refresh)
    return _status(conn)


@router.delete("/drive/connection", summary="Disconnect Google Drive (files in Drive are kept)")
def drive_disconnect(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if db.query(Job).filter(Job.user_id == user.id, Job.status.in_(("queued", "running"))).first():
        raise HTTPException(409, "Wait for queued and running jobs to finish before disconnecting Drive.")
    conn = _connection(db, user.id)
    if conn is None:
        return _status(None)
    try:
        drive.revoke(drive.decrypt(conn.refresh_token_enc))
    except drive.DriveError:
        pass
    db.delete(conn)
    db.commit()
    return _status(None)


@router.get("/drive/folders", summary="Browse my Drive folders (to pick a workspace)")
def drive_folders(parent: str = Query(default="root", max_length=128), db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    conn = _require_connection(db, user)
    with _drive_errors(db, conn):
        d = drive.Drive(conn)
        path = [{"id": "root", "name": "My Drive"}] if parent == "root" else d.folder_path(parent)
        folders = [{"id": f["id"], "name": f["name"]} for f in d.children(parent, folders_only=True)]
    return {"path": path, "folders": folders}


# ─────────────── workspaces ───────────────
@router.get("/workspaces", summary="My workspaces")
def list_workspaces(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Workspace).filter(Workspace.user_id == user.id).order_by(Workspace.created_at.desc()).all()
    return [_ws_out(w) for w in rows]


@router.post("/workspaces", status_code=201, summary="Use a Drive folder as a workspace")
def create_workspace(payload: WorkspaceCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conn = _require_connection(db, user)
    if payload.folder_id == "root":
        raise HTTPException(status_code=422, detail="Pick a folder inside My Drive, not My Drive itself.")
    if db.query(Workspace).filter(Workspace.user_id == user.id,
                                  Workspace.drive_folder_id == payload.folder_id).first():
        raise HTTPException(status_code=409, detail="That folder is already one of your workspaces.")
    with _drive_errors(db, conn):
        d = drive.Drive(conn)
        folder = d.get(payload.folder_id)
        if folder.get("mimeType") != drive.FOLDER or folder.get("trashed"):
            raise HTTPException(status_code=422, detail="Pick a folder (not a file) that is not in the trash.")
        path = " / ".join(p["name"] for p in d.folder_path(payload.folder_id))
    ws = Workspace(user_id=user.id, name=payload.name or folder["name"], drive_folder_id=folder["id"],
                   drive_folder_path=path[:500])
    db.add(ws)
    db.commit()
    db.refresh(ws)
    return _ws_out(ws)


@router.get("/workspaces/{workspace_id}", summary="A workspace and the files in its Drive folder")
def get_workspace(workspace_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ws = _workspace(db, user, workspace_id)
    conn = _require_connection(db, user)
    with _drive_errors(db, conn):
        files, truncated = drive.Drive(conn).walk(ws.drive_folder_id)
    ids = {f["id"] for f in files}
    return {
        **_ws_out(ws), "files": files, "truncated": truncated,
        "script_missing": bool(ws.script_file_id and ws.script_file_id not in ids),
        "config_missing": bool(ws.config_file_id and ws.config_file_id not in ids),
        "script_types": SCRIPT_TYPES, "config_types": CONFIG_TYPES,
    }


@router.put("/workspaces/{workspace_id}/marks", summary="Mark the training script and the config file")
def mark_files(workspace_id: int, payload: WorkspaceMarks, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    ws = _workspace(db, user, workspace_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        return _ws_out(ws)
    conn = _require_connection(db, user)
    with _drive_errors(db, conn):
        files = {f["id"]: f for f in drive.Drive(conn).walk(ws.drive_folder_id)[0]}

    def pick(file_id: str | None, allowed: tuple, label: str) -> tuple[str | None, str | None]:
        if file_id is None:
            return None, None
        f = files.get(file_id)
        if f is None:
            raise HTTPException(status_code=404, detail=f"That {label} is not in this workspace's folder.")
        if _ext(f["path"]) not in allowed:
            raise HTTPException(status_code=422,
                                detail=f"The {label} must be one of: {', '.join(allowed)}.")
        return f["id"], f["path"][:500]

    if "script_file_id" in changes:
        ws.script_file_id, ws.script_path = pick(changes["script_file_id"], SCRIPT_TYPES, "training script")
    if "config_file_id" in changes:
        ws.config_file_id, ws.config_path = pick(changes["config_file_id"], CONFIG_TYPES, "config file")
    if ws.script_file_id and ws.script_file_id == ws.config_file_id:
        raise HTTPException(status_code=422, detail="The training script and the config file must be different files.")
    db.commit()
    db.refresh(ws)
    return _ws_out(ws)


@router.delete("/workspaces/{workspace_id}", summary="Stop using a folder as a workspace (Drive is untouched)")
def delete_workspace(workspace_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ws = _workspace(db, user, workspace_id)
    if db.query(Job).filter(Job.user_id == user.id, Job.workspace_drive_folder == ws.drive_folder_id,
                            Job.status.in_(("queued", "running"))).first():
        raise HTTPException(409, "This workspace is still in use by a job.")
    db.query(JobOutput).filter(JobOutput.workspace_id == ws.id).update({JobOutput.workspace_id: None})
    db.delete(ws)
    db.commit()
    return {"deleted": True, "id": workspace_id}


@router.get("/workspaces/{workspace_id}/results", summary="Jobs run from this workspace and the files they saved")
def workspace_results(workspace_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ws = _workspace(db, user, workspace_id)
    jobs = (db.query(Job).filter(Job.user_id == user.id, Job.workspace_drive_folder == ws.drive_folder_id)
            .order_by(Job.created_at.desc(), Job.id.desc()).limit(25).all())
    outputs = {}
    if jobs:
        for o in (db.query(JobOutput).filter(JobOutput.job_id.in_([j.id for j in jobs]))
                  .order_by(JobOutput.path.asc()).all()):
            outputs.setdefault(o.job_id, []).append({
                "id": o.id, "kind": o.kind, "path": o.path, "size_bytes": o.size_bytes,
                "drive_link": o.drive_link, "created_at": o.created_at})
    return [{"job": {"id": j.id, "name": j.name, "status": j.status, "started_at": j.started_at,
                     "finished_at": j.finished_at},
             "files": outputs.get(j.id, [])} for j in jobs]


@router.get("/workspaces/results/{output_id}/download", summary="Download one checkpoint / output file")
def download_output(output_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    out = db.get(JobOutput, output_id)
    job = db.get(Job, out.job_id) if out else None
    if out is None or job is None or job.user_id != user.id:
        raise HTTPException(status_code=404, detail="File not found.")
    conn = _require_connection(db, user)
    with _drive_errors(db, conn):
        resp = drive.Drive(conn).download(out.drive_file_id)
    name = out.path.rsplit("/", 1)[-1]
    encoded = quote(name, safe="")
    filename = f'filename="{name}"' if encoded == name else f"filename*=UTF-8''{encoded}"
    return StreamingResponse(resp.iter_content(64 * 1024), media_type="application/octet-stream",
                             headers={"Content-Disposition": f"attachment; {filename}"})


# ─────────────── worker agent ───────────────
def _agent_job(db: Session, job_id: int, node: Node) -> Job:
    job = db.get(Job, job_id)
    rental = db.get(Rental, job.rental_id) if job and job.rental_id else None
    if job is None or rental is None or rental.node_id != node.id or job.status != "running":
        raise HTTPException(status_code=404, detail="That job is not running on this node.")
    return job


def _job_workspace(db: Session, job: Job) -> tuple[Workspace, DriveConnection]:
    ws = None
    if job.workspace_drive_folder:
        ws = db.query(Workspace).filter(Workspace.user_id == job.user_id,
                                        Workspace.drive_folder_id == job.workspace_drive_folder).first()
    if ws is None:
        raise HTTPException(status_code=404, detail="This job has no workspace.")
    conn = _connection(db, job.user_id)
    if conn is None or conn.status != "connected":
        raise HTTPException(status_code=409, detail="The researcher's Google Drive is not connected.")
    return ws, conn


@router.get("/agent/jobs/{job_id}/files", summary="[worker agent] Files to copy into the job's isolated folder")
def agent_files(job_id: int, db: Session = Depends(get_db), node: Node = Depends(get_agent_node)):
    job = _agent_job(db, job_id, node)
    ws, conn = _job_workspace(db, job)
    with _drive_errors(db, conn):
        files, truncated = drive.Drive(conn).walk(ws.drive_folder_id)
    if truncated:
        raise HTTPException(422, "Drive could not list the entire project.")
    recovery = db.query(JobRecovery).filter_by(replacement_id=job.id).first()
    resume_path = None
    if recovery:
        output = db.get(JobOutput, recovery.checkpoint_id)
        resume_path = job.checkpoint_dir + "/resume-" + str(output.id) + "-" + output.path.split("/")[-1]
        if any(f["path"].casefold() == resume_path.casefold() for f in files):
            raise HTTPException(409, "Checkpoint conflicts with a workspace file.")
        files.append(dict(id=output.drive_file_id, path=resume_path, size=output.size_bytes, copyable=True))
    return {
        "resume_path": resume_path,
        "workspace": ws.name, "script_path": ws.script_path, "config_path": ws.config_path,
        "files": [{"id": f["id"], "path": f["path"], "size": f["size"],
                   "signature": drive.sign(job.id, node.id, f["id"])} for f in files if f["copyable"]],
        "skipped": [f["path"] for f in files if not f["copyable"]],
    }


@router.get("/agent/jobs/{job_id}/files/{file_id}", summary="[worker agent] Download one workspace file")
def agent_file(job_id: int, file_id: str, signature: str = Query(..., max_length=80),
               db: Session = Depends(get_db), node: Node = Depends(get_agent_node)):
    job = _agent_job(db, job_id, node)
    if not drive.check_signature(signature, job.id, node.id, file_id):
        raise HTTPException(status_code=403, detail="That file was not handed to this job.")
    _, conn = _job_workspace(db, job)
    with _drive_errors(db, conn):
        resp = drive.Drive(conn).download(file_id)
    return StreamingResponse(resp.iter_content(64 * 1024), media_type="application/octet-stream")


def _output_path(job: Job, raw: str) -> tuple[str, str]:
    """Validate a path the agent wants to upload: relative, inside outputs/ or checkpoints/."""
    clean = raw.replace("\\", "/").strip()
    if not clean or clean.startswith("/") or re.match(r"^[A-Za-z]:", clean) or ".." in clean.split("/"):
        raise HTTPException(status_code=422, detail="Output paths must be relative to the job folder.")
    clean = normpath(clean)
    for kind, folder in (("checkpoint", job.checkpoint_dir or "checkpoints"), ("output", job.output_dir or "outputs")):
        folder = normpath(folder.replace("\\", "/").strip("/"))
        if clean.startswith(folder + "/"):
            return kind, clean
    raise HTTPException(status_code=422, detail="Only files in the job's output and checkpoint folders are saved.")


def _upload_job(db, node, job_id, path, recovery, *, lock=False):
    if not recovery:
        return _agent_job(db, job_id, node)
    # A disconnected worker may send one last checkpoint. No workspace reads,
    # output writes, or replacement of a checkpoint already selected for resume.
    query = (db.query(Job).join(Rental, Rental.id == Job.rental_id).join(JobRun, JobRun.job_id == Job.id)
             .filter(Job.id == job_id, Rental.node_id == node.id))
    job = (query.populate_existing().with_for_update() if lock else query).first()
    if not job:
        raise HTTPException(404, "Job assignment not found.")
    if job.status == "running":
        raise HTTPException(409, "Waiting for the worker assignment to close.")
    if job.status != "interrupted" or db.get(JobRecovery, job_id, with_for_update=lock):
        raise HTTPException(410, "The original worker can discard its recovery copy.")
    kind, clean = _output_path(job, path)
    prefix = (job.checkpoint_dir or "checkpoints") + "/recovered/"
    if kind != "checkpoint" or not clean.startswith(prefix) or "/" in clean[len(prefix):]:
        raise HTTPException(422, "Expected a recovery checkpoint.")
    if (db.query(JobOutput.id).filter(JobOutput.job_id == job.id, JobOutput.kind == "checkpoint",
                                      JobOutput.path.startswith(prefix, autoescape=True)).first()):
        raise HTTPException(410, "The recovery copy was already synchronized.")
    return job


def _save_output(db: Session, node: Node, job_id: int, path: str, data, size: int, recovery=False) -> dict:
    if recovery:
        begin_write(db)
    job = _upload_job(db, node, job_id, path, recovery, lock=True)
    if recovery and size == 0:
        raise HTTPException(422, "A recovery checkpoint must contain data.")
    kind, clean = _output_path(job, path)
    existing = db.query(JobOutput).filter_by(job_id=job.id, path=clean).first()
    if existing:
        if existing.size_bytes != size or existing.path != clean:
            raise HTTPException(409, "Conflicting output already saved.")
        return {"id": existing.id, "kind": kind, "path": clean, "drive_link": existing.drive_link}
    ws, conn = _job_workspace(db, job)
    with _drive_errors(db, conn):
        d = drive.Drive(conn)
        root = conn.results_folder_id
        if root:
            try:
                root = None if d.get(root, "id,trashed").get("trashed") else root
            except drive.DriveError as e:
                if e.status not in (403, 404):
                    raise
                root = None
        if not root:
            root = d.find_or_create_folder(drive.RESULTS_FOLDER, None)
            conn.results_folder_id = root
        parent = d.find_or_create_folder(ws.name, root)
        parent = d.find_or_create_folder(f"job-{job.id} {job.name}"[:120], parent)
        *dirs, filename = clean.split("/")
        for name in dirs:
            parent = d.find_or_create_folder(name, parent)
        uploaded = d.upload(filename, parent, data)
    out = JobOutput(job_id=job.id, workspace_id=ws.id, kind=kind, path=clean, size_bytes=size,
                    drive_file_id=uploaded["id"], drive_link=uploaded.get("webViewLink"))
    db.add(out)
    db.commit()
    return {"id": out.id, "kind": kind, "path": clean, "drive_link": out.drive_link}


@router.post("/agent/jobs/{job_id}/outputs", status_code=201,
             summary="[worker agent] Save one output / checkpoint file to the researcher's Drive (raw bytes body)")
async def agent_upload(job_id: int, request: Request, path: str = Query(..., max_length=500), recovery: bool = False,
                       db: Session = Depends(get_db), node: Node = Depends(get_agent_node)):
    job = _upload_job(db, node, job_id, path, recovery)
    _output_path(job, path)
    # Keep large model checkpoints off the Python heap. Close the temporary file even on disconnect.
    with SpooledTemporaryFile(max_size=8 * 1024 * 1024) as data:
        async for chunk in request.stream():
            await run_in_threadpool(data.write, chunk)
        size = data.tell()
        data.seek(0)
        db.rollback()  # recheck the assignment after the potentially long transfer
        body = data.read() if size <= 8 * 1024 * 1024 else data
        return await run_in_threadpool(_save_output, db, node, job_id, path, body, size, recovery)
