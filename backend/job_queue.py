"""Per-rental training queues. Writers lock the node and rental before touching the queue."""
from datetime import datetime

from sqlalchemy import func

from models import Job, QueueEntry, RentalNotice, RentalQueue


def settings(db, rental_id, *, lock=False, create=False):
    options = db.get(RentalQueue, rental_id, with_for_update=lock, populate_existing=lock)
    if options is None and create:
        options = RentalQueue(rental_id=rental_id)
        db.add(options)
        db.flush()
    return options


def enqueue(db, job):
    # Dispatch order must survive databases that round timestamps to seconds.
    # The rental lock serializes appends, including launches of older drafts.
    db.flush()
    last = (db.query(QueueEntry.sort_rank).join(Job, Job.id == QueueEntry.job_id)
            .filter(Job.rental_id == job.rental_id, Job.status == "queued")
            .order_by(QueueEntry.sort_rank.desc()).with_for_update().first())
    rank = (last[0] if last else 0) + 1
    db.add(QueueEntry(job_id=job.id, submitted_at=datetime.utcnow(), sort_rank=rank))


def ordered(db, rental, *, lock=False, states=("queued",)):
    # Include jobs submitted by older versions that have no queue entry.
    query = (db.query(Job, QueueEntry).outerjoin(QueueEntry, QueueEntry.job_id == Job.id)
             .filter(Job.rental_id == rental.id, Job.user_id == rental.renter_id, Job.status.in_(states))
             .order_by(QueueEntry.sort_rank.isnot(None), QueueEntry.sort_rank,
                       func.coalesce(QueueEntry.submitted_at, Job.created_at), Job.id))
    return query.populate_existing().with_for_update() if lock else query


def pause_after_failure(db, job):
    options = settings(db, job.rental_id, lock=True)
    if options and options.pause_on_failure and not options.paused:
        options.paused = True
        options.paused_by_job_id = job.id


def close_waiting(db, rental, when):
    """Keep history and notify only the researcher. Never interrupt an upload in progress."""
    waiting = ordered(db, rental, lock=True).all()
    if not waiting:
        return
    for job, _ in waiting:
        job.status = "interrupted"
        job.finished_at = when
    options = settings(db, rental.id, lock=True, create=True)
    if not options.unstarted_count:
        options.unstarted_count = len(waiting)
        db.add(RentalNotice(rental_id=rental.id, recipient_id=rental.renter_id,
                            event="queue_ended", hours=rental.hours))
    db.flush()
