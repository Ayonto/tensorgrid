"""Fill a LOCAL practice database with GPUs, rentals, jobs and logs.

It refuses to touch the hosted TiDB database. Run it from the backend folder:

    cd G:\\Tensorgrid\\backend
    $env:DATABASE_URL = 'sqlite:///./practice.db'; $env:DB_SSL = 'false'; $env:DEV_LOGIN = 'true'
    python ..\\JUNU-docs\\templates\\demo_data.py --fresh --live   # new data, GPUs online, a job training
    python ..\\JUNU-docs\\templates\\demo_data.py --live           # continue with the old data

Start this BEFORE the backend and keep it running. When it stops, no GPU reports
any more, and the backend ends the practice rental after 30 seconds (like a real host).

Sign in as Shahriar Rahman (researcher), Rafiq Hasan (host) or Platform Admin.
"""
import argparse
import math
import os
import random
import sys
import time
from datetime import datetime, timedelta
from decimal import Decimal

sys.path.insert(0, os.getcwd())
sys.stdout.reconfigure(encoding="utf-8")

try:
    from database import SessionLocal, engine
except ModuleNotFoundError:
    sys.exit("Run this from the backend folder:  cd G:\\Tensorgrid\\backend")

if engine.dialect.name != "sqlite":
    sys.exit("STOPPED: this terminal points at the hosted database. Set DATABASE_URL to the practice "
             "SQLite file first (see the top of this script).")

import seed  # noqa: E402
from models import (  # noqa: E402
    DriveConnection, Job, JobLog, JobOutput, JobRun, Node, NodeTelemetry, NodeVerification, QueueEntry, Rental,
    RentalNotice, User, Wallet, Workspace, WorkspaceViolation,
)
from billing import record_txn, reserve_escrow  # noqa: E402
from verification import registered  # noqa: E402

GPUS = [  # gpu, vram, cpu, cores, ram, disk, pythons, rate
    ("RTX 4080", 16, "Core i7-13700K", 16, 32, 300, ["3.11", "3.12"], 72),
    ("RTX 3090", 24, "Ryzen 7 5800X", 8, 64, 500, ["3.10", "3.11"], 65),
    ("GTX 1650 SUPER", 4, "Ryzen 5 3600", 6, 16, 80, ["3.11"], 12),
    ("RTX A6000", 48, "EPYC 7302P", 16, 128, 900, ["3.10", "3.11", "3.12", "3.13"], 180),
    ("Tesla T4", 16, "Xeon Silver 4210", 10, 64, 250, ["3.9", "3.10"], 40),
    ("RTX 4070 Ti", 12, "Core i5-13600K", 14, 32, 150, ["3.12", "3.13"], 48),
]
LIVE_JOB = "live-resnet-demo"


def training_log(epochs, total, start=1):
    for e in range(start, epochs + 1):
        loss = 2.3 * math.exp(-e / (total / 2.5)) + random.uniform(0, .05)
        yield (f"Epoch {e}/{total} loss={loss:.4f} val_loss={loss * 1.15 + .03:.4f} "
               f"accuracy={min(.99, 1 - loss / 2.6):.3f} lr={1e-3 * .95 ** e:.2e}\n")


def sample(node, when):
    return NodeTelemetry(
        node_id=node.id, reported_at=when, gpu_util_pct=random.randint(70, 98),
        vram_used_gb=round(node.vram_gb * random.uniform(.5, .85), 1), vram_total_gb=node.vram_gb,
        gpu_temp_c=random.randint(62, 79), cpu_util_pct=random.randint(20, 60),
        ram_used_gb=round(node.system_ram_gb * .4, 1), ram_total_gb=node.system_ram_gb,
        simulated=False, gpu_name=node.gpu_model)


def add_logs(db, job, lines, when):
    db.add(JobLog(job_id=job.id, sequence=1, stream="worker", content="Running train.py\n", created_at=when))
    for i, line in enumerate(lines, 2):
        db.add(JobLog(job_id=job.id, sequence=i, stream="stdout", content=line,
                      created_at=when + timedelta(seconds=20 * i)))


def create(db):
    if db.query(Job).filter_by(name=LIVE_JOB).first():
        print("Practice data is already there. Add --fresh to start again.")
        return
    now = datetime.utcnow()
    me = db.query(User).filter_by(email="shahriar@g.bracu.ac.bd").one()
    host = db.query(User).filter_by(email="rafiq.h@gmail.com").one()
    for i, (gpu, vram, cpu, cores, ram, disk, py, rate) in enumerate(GPUS):
        db.add(Node(host_id=host.id, gpu_model=gpu, vram_gb=vram, cpu_model=cpu, cpu_cores=cores, system_ram_gb=ram,
                    work_path="D:\\TensorGrid", free_disk_gb=disk, python_versions=py, hourly_rate=Decimal(rate),
                    temperature_limit_c=83, status="online", agent_api_key=f"tg_live_practice{i}",
                    sessions_count=10 * i, interrupted_count=i))
    db.flush()
    for node in db.query(Node).filter(Node.gpu_model != "RTX 3060"):
        db.add(NodeVerification(node_id=node.id, current=True, status="verified", reason="report",
                                registered=registered(node), detected=registered(node), mismatched_fields=[]))
    rented = db.query(Node).filter_by(gpu_model="RTX 4080").one()
    past = db.query(Node).filter_by(gpu_model="RTX 3090").one()
    rented.status = "busy"
    active = Rental(node_id=rented.id, renter_id=me.id, hours=8, locked_rate=72, max_cost=576, status="active",
                    started_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=7))
    old = Rental(node_id=past.id, renter_id=me.id, hours=3, locked_rate=65, max_cost=195, status="completed",
                 started_at=now - timedelta(days=2), ends_at=now - timedelta(days=2, hours=-3),
                 used_minutes=180, actual_cost=195)
    db.add_all([active, old, Workspace(user_id=me.id, name="resnet-finetune", drive_folder_id="practice-folder",
                                       drive_folder_path="My Drive / research / resnet", script_path="train.py",
                                       script_file_id="f-train")])
    db.flush()

    def job(name, status, rental, age, seconds=0, **extra):
        started = now - age if seconds else None
        row = Job(name=name, status=status, rental_id=rental.id, user_id=me.id, python_version="3.11",
                  workspace_drive_folder="practice-folder", entry_command="python train.py",
                  arguments="--epochs 30 --batch-size 64", dependency_file="requirements.txt",
                  created_at=now - age, started_at=started, duration_seconds=seconds if status != "running" else 0,
                  finished_at=started + timedelta(seconds=seconds) if seconds and status != "running" else None, **extra)
        db.add(row)
        db.flush()
        return row

    done = job("bert-classifier", "completed", old, timedelta(days=2), 5400)
    add_logs(db, done, training_log(20, 20), done.started_at)
    db.add(JobRun(job_id=done.id, exit_code=0, last_contact=done.finished_at))
    db.add_all([JobOutput(job_id=done.id, kind="output", path="outputs/model.pt", size_bytes=45_678_901, drive_file_id="p1"),
                JobOutput(job_id=done.id, kind="checkpoint", path="checkpoints/epoch20.pt", size_bytes=91_234_567,
                          drive_file_id="p2")])
    db.add(sample(past, done.started_at + timedelta(minutes=5)))
    bad = job("gan-experiment", "failed", old, timedelta(days=1), 65)
    add_logs(db, bad, training_log(2, 20), bad.started_at)
    db.add(JobLog(job_id=bad.id, sequence=10, stream="stderr", created_at=bad.finished_at,
                  content="Traceback (most recent call last):\n  File \"train.py\", line 41\nRuntimeError: CUDA error: out of memory\n"))
    db.add(JobRun(job_id=bad.id, exit_code=1, message="Python exited with code 1.", last_contact=bad.finished_at))
    job("stopped-run", "stopped", old, timedelta(days=1), 300)
    job("draft-llama-lora", "draft", active, timedelta(hours=3))
    live = job(LIVE_JOB, "running", active, timedelta(minutes=4), 1)
    db.add(JobRun(job_id=live.id, active_node_id=rented.id, last_contact=now))
    add_logs(db, live, training_log(6, 200), live.started_at)
    for i, name in enumerate(("queue-unet", "queue-yolo", "queue-whisper"), 1):
        row = job(name, "queued", active, timedelta(minutes=10 - i))
        db.add(QueueEntry(job_id=row.id, submitted_at=row.created_at, sort_rank=i))
    more(db, me, host, active, old, job, now)
    db.commit()
    print("\nPractice data is ready: 8 GPUs, 1 active rental, 1 waiting request, 9 jobs, wallet history and blocked accesses.")


def more(db, me, host, active, old, job, now):
    """Wallet history with real escrow, a waiting request, blocked accesses, telemetry and an interrupted job."""
    mine, his = (db.query(Wallet).filter_by(user_id=u.id).one() for u in (me, host))

    def at(txn, when):
        txn.created_at = when

    def finished(rental, minutes, reason):
        """The same entries that billing.settle() writes."""
        cost = (rental.locked_rate * minutes / 60).quantize(Decimal("0.01"))
        at(reserve_escrow(db, mine, rental.max_cost, reference=f"Rental #{rental.id}", rental_id=rental.id), rental.started_at)
        end = rental.started_at + timedelta(minutes=minutes)
        mine.reserved -= rental.max_cost
        at(record_txn(db, mine, type="charge", amount=-cost, rental_id=rental.id,
                      reference=f"Rental #{rental.id} · {minutes} min from escrow"), end)
        his.balance += cost
        at(record_txn(db, his, type="earning", amount=cost, rental_id=rental.id,
                      reference=f"Rental #{rental.id} · {db.get(Node, rental.node_id).gpu_model} · {minutes} min"), end)
        if rental.max_cost > cost:
            mine.balance += rental.max_cost - cost
            at(record_txn(db, mine, type="refund", amount=rental.max_cost - cost, rental_id=rental.id,
                          reference=f"Rental #{rental.id} · {reason} · unused escrow"), end)
        rental.used_minutes, rental.actual_cost, rental.status = minutes, cost, reason

    at(record_txn(db, mine, type="topup", amount=Decimal(5000), status="verified", reference="shurjoPay Sandbox",
                  gateway_ref="practice-order"), now - timedelta(days=5))
    t4 = db.query(Node).filter_by(gpu_model="Tesla T4").one()
    lost = Rental(node_id=t4.id, renter_id=me.id, hours=5, locked_rate=Decimal(40), max_cost=Decimal(200),
                  started_at=now - timedelta(days=3), ends_at=now - timedelta(days=3, hours=-5))
    db.add(lost)
    db.flush()
    for rental in (lost, old, active):
        rental.created_at = rental.started_at
    finished(lost, 180, "interrupted")
    old.locked_rate, old.max_cost = Decimal(65), Decimal(195)
    finished(old, 180, "completed")
    active.locked_rate, active.max_cost = Decimal(72), Decimal(576)
    hold = reserve_escrow(db, mine, active.max_cost, reference=f"Rental #{active.id} · RTX 4080", rental_id=active.id)
    hold.created_at, active.escrow_txn_id = active.started_at, hold.id

    other = db.query(User).filter_by(email="ayesha.k@gmail.com").one()
    small = db.query(Node).filter_by(gpu_model="GTX 1650 SUPER").one()
    small.auto_accept = False
    ask = Rental(node_id=small.id, renter_id=other.id, hours=4, locked_rate=Decimal(12), max_cost=Decimal(48),
                 status="requested", start_mode="scheduled", created_at=now - timedelta(minutes=20))
    db.add(ask)
    db.flush()
    ask.escrow_txn_id = reserve_escrow(db, db.query(Wallet).filter_by(user_id=other.id).one(), ask.max_cost,
                                       reference=f"Rental #{ask.id} · GTX 1650 SUPER", rental_id=ask.id).id
    for rental, event in ((active, "confirmed"), (ask, "requested")):
        for person in (rental.renter_id, host.id):
            db.add(RentalNotice(rental_id=rental.id, recipient_id=person, event=event, hours=rental.hours))

    stopped = db.query(Job).filter_by(name="stopped-run").one()
    done = db.query(Job).filter_by(name="bert-classifier").one()
    for j, hours, what, path, why in (
            (done, 47, "open", "../other-job/model.pt", "path uses '..' to leave the workspace"),
            (stopped, 24, "open", "C:/Users/host/Documents/notes.txt", "absolute path outside the workspace"),
            (stopped, 23.9, "listdir", "C:/Users", "absolute path outside the workspace"),
            (stopped, 23.8, "spawn", "cmd.exe", "starting other programs is not allowed")):
        db.add(WorkspaceViolation(node_id=old.node_id, job_id=j.id, operation=what, attempted_path=path, reason=why,
                                  job_stopped=what == "spawn", created_at=now - timedelta(hours=hours)))
    for node in db.query(Node).filter(Node.gpu_model != "RTX 3060"):
        for minute in range(58, 0, -2):
            db.add(sample(node, now - timedelta(minutes=minute)))

    db.add(DriveConnection(user_id=me.id, google_email="practice@example.com", refresh_token_enc="practice"))
    cut = job("whisper-finetune", "interrupted", lost, timedelta(days=3), 10800)
    add_logs(db, cut, training_log(12, 40), cut.started_at)
    db.add(JobRun(job_id=cut.id, last_contact=cut.finished_at, message="Host reports stopped. Billing ended at the last valid report."))
    for epoch in (6, 12):
        db.add(JobOutput(job_id=cut.id, kind="checkpoint", path=f"checkpoints/epoch{epoch}.pt", size_bytes=52_428_800,
                         drive_file_id=f"cut{epoch}", created_at=cut.started_at + timedelta(hours=epoch / 4)))
    db.add(NodeVerification(node_id=t4.id, status="mismatch", reason="report", checked_at=now - timedelta(days=6),
                            registered=registered(t4), detected={**registered(t4), "system_ram_gb": 32},
                            mismatched_fields=["system_ram_gb"]))
    t4.verification and setattr(t4.verification, "checked_at", now - timedelta(days=5))


def keep_live(db):
    print("Keeping practice GPUs online. Press Ctrl+C to stop.")
    while True:
        now = datetime.utcnow()
        for node in db.query(Node).filter(Node.gpu_model != "RTX 3060", Node.status != "removed"):
            db.add(sample(node, now))
            busy = db.query(Rental.id).filter_by(node_id=node.id, status="active").first()
            node.status = "busy" if busy else "online"
        db.query(NodeTelemetry).filter(NodeTelemetry.reported_at < now - timedelta(days=3)).delete()
        job = db.query(Job).filter_by(name=LIVE_JOB).first()
        run = job and db.get(JobRun, job.id)
        if job and job.status in ("running", "interrupted") and run:
            if run.stop_requested:
                job.status, job.finished_at, run.active_node_id, run.stop_requested = "stopped", now, None, False
            else:
                rental = db.get(Rental, job.rental_id)
                job.status, job.finished_at, run.active_node_id, run.last_contact = "running", None, rental.node_id, now
                last = db.query(JobLog.sequence).filter_by(job_id=job.id).order_by(JobLog.sequence.desc()).first()[0]
                line = list(training_log(min(last, 200), 200, start=min(last, 200)))[0]
                db.add(JobLog(job_id=job.id, sequence=last + 1, stream="stdout", content=line, created_at=now))
        db.commit()
        time.sleep(5)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--live", action="store_true", help="keep GPUs online and the demo job training")
    args.add_argument("--fresh", action="store_true", help="delete the old practice data first")
    args = args.parse_args()
    live = args.live
    seed.seed(reset=args.fresh)
    session = SessionLocal()
    try:
        create(session)
        if live:
            keep_live(session)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        session.close()
