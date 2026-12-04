"""Applications, bookings, team confirmation, cancellation, and 1-tap replacement routes."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, log_event, require_roles
from app.core.errors import AppError
from app.db.session import get_db
from app.models.capability import Group
from app.models.catalog import Crop, Task
from app.models.job import Application, Booking, BookingWorker, Job
from app.models.user import Location, User
from app.services.matching_adapter import run_job_matching
from app.services.notifications import dispatch_notification

applications_router = APIRouter(tags=["applications"])
bookings_router = APIRouter(prefix="/bookings", tags=["bookings"])


class ApplyIn(BaseModel):
    group_id: str | None = None
    headcount: int = Field(default=1, ge=1, le=50)
    role_slot: str | None = None
    note: str | None = None


class InviteIn(BaseModel):
    worker_user_id: str
    group_id: str | None = None
    headcount: int = Field(default=1, ge=1, le=50)
    role_slot: str | None = None


class RespondIn(BaseModel):
    action: str = Field(..., pattern="^(accept|decline)$")


class ConfirmBookingIn(BaseModel):
    application_id: str | None = None


class CancelBookingIn(BaseModel):
    worker_user_id: str | None = None
    reason: str | None = None


class ReplaceIn(BaseModel):
    cancelled_worker_user_id: str | None = None
    replacement_worker_user_id: str
    headcount: int = Field(default=1, ge=1, le=50)


def _sync_booking_counts(db: Session, booking: Booking, job: Job) -> None:
    active_bws = db.scalars(
        select(BookingWorker).where(
            BookingWorker.booking_id == booking.id,
            BookingWorker.status.in_(["confirmed", "in_progress", "completed"]),
        )
    ).all()
    confirmed = sum(bw.headcount for bw in active_bws)
    booking.workers_confirmed = confirmed
    if confirmed >= job.workers_needed:
        job.status = "confirmed"
    elif confirmed > 0:
        job.status = "partially_filled"
    else:
        job.status = "open"


@applications_router.post("/jobs/{job_id}/apply", status_code=status.HTTP_201_CREATED)
def apply_to_job(
    job_id: str,
    payload: ApplyIn,
    worker: User = Depends(require_roles(["worker", "provider"])),
    db: Session = Depends(get_db),
) -> dict:
    job = db.get(Job, job_id)
    if not job:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)

    existing = db.scalars(
        select(Application).where(
            Application.job_id == job_id,
            Application.worker_user_id == worker.id,
            Application.status.in_(["pending", "invited", "accepted_by_worker", "confirmed"]),
        )
    ).first()
    if existing:
        return {"id": existing.id, "status": existing.status, "idempotent": True}

    headcount = payload.headcount
    if payload.group_id:
        grp = db.get(Group, payload.group_id)
        if grp:
            headcount = grp.member_count

    app_row = Application(
        job_id=job_id,
        worker_user_id=worker.id,
        group_id=payload.group_id,
        initiated_by="worker",
        status="accepted_by_worker",
        headcount=headcount,
        role_slot=payload.role_slot,
        note=payload.note,
    )
    db.add(app_row)
    db.flush()

    farmer = db.get(User, job.farmer_user_id)
    dispatch_notification(
        db,
        user_id=job.farmer_user_id,
        title_key="notif.worker_applied.title",
        body_key="notif.worker_applied.body",
        params={"worker_name": worker.full_name, "job_id": job.id},
        is_important=True,
        phone=farmer.phone if farmer else None,
    )
    log_event(db, worker.id, "application", app_row.id, "applied", {"job_id": job.id})
    db.commit()
    return {"id": app_row.id, "status": app_row.status, "headcount": app_row.headcount}


@applications_router.post("/jobs/{job_id}/invite", status_code=status.HTTP_201_CREATED)
def invite_worker_to_job(
    job_id: str,
    payload: InviteIn,
    farmer: User = Depends(require_roles(["farmer", "provider"])),
    db: Session = Depends(get_db),
) -> dict:
    job = db.get(Job, job_id)
    if not job or job.farmer_user_id != farmer.id:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    worker = db.get(User, payload.worker_user_id)
    if not worker:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)

    existing = db.scalars(
        select(Application).where(
            Application.job_id == job_id,
            Application.worker_user_id == worker.id,
            Application.status.in_(["invited", "accepted_by_worker", "confirmed"]),
        )
    ).first()
    if existing:
        return {"id": existing.id, "status": existing.status, "idempotent": True}

    app_row = Application(
        job_id=job_id,
        worker_user_id=worker.id,
        group_id=payload.group_id,
        initiated_by="farmer",
        status="invited",
        headcount=payload.headcount,
        role_slot=payload.role_slot,
    )
    db.add(app_row)
    db.flush()

    dispatch_notification(
        db,
        user_id=worker.id,
        title_key="notif.job_invite.title",
        body_key="notif.job_invite.body",
        params={"job_id": job.id, "wage": job.wage_amount},
        is_important=True,
        phone=worker.phone,
    )
    log_event(
        db,
        farmer.id,
        "application",
        app_row.id,
        "invited",
        {"job_id": job.id, "worker_user_id": worker.id},
    )
    db.commit()
    return {"id": app_row.id, "status": app_row.status, "worker_user_id": worker.id}


@applications_router.get("/applications/my")
def my_applications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    apps = db.scalars(
        select(Application).where(Application.worker_user_id == user.id).order_by(Application.created_at.desc())
    ).all()
    my_jobs = db.scalars(select(Job).where(Job.farmer_user_id == user.id)).all()
    my_job_ids = [j.id for j in my_jobs]
    if my_job_ids:
        farmer_apps = db.scalars(
            select(Application)
            .where(Application.job_id.in_(my_job_ids))
            .order_by(Application.created_at.desc())
        ).all()
        seen = {a.id for a in apps}
        for fa in farmer_apps:
            if fa.id not in seen:
                apps.append(fa)

    out = []
    for a in apps:
        job = db.get(Job, a.job_id)
        if not job:
            continue
        crop = db.get(Crop, job.crop_id)
        task = db.get(Task, job.task_id)
        loc = db.get(Location, job.location_id)
        w = db.get(User, a.worker_user_id)
        f = db.get(User, job.farmer_user_id)
        out.append(
            {
                "id": a.id,
                "job_id": a.job_id,
                "worker_user_id": a.worker_user_id,
                "worker_name": w.full_name if w else "Worker",
                "farmer_name": f.full_name if f else "Farmer",
                "crop_code": crop.code if crop else "",
                "crop_name_kn": crop.name_kn if crop else "",
                "crop_name_en": crop.name_en if crop else "",
                "crop_name_hi": crop.name_hi if crop else "",
                "task_code": task.code if task else "",
                "task_name_kn": task.name_kn if task else "",
                "task_name_en": task.name_en if task else "",
                "task_name_hi": task.name_hi if task else "",
                "village": loc.village if loc else "Sullia",
                "start_date": job.start_date.isoformat(),
                "wage_amount": job.wage_amount,
                "headcount": a.headcount,
                "initiated_by": a.initiated_by,
                "status": a.status,
            }
        )
    return out


@applications_router.post("/applications/{app_id}/respond")
def respond_to_application(
    app_id: str,
    payload: RespondIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    app_row = db.get(Application, app_id)
    if not app_row:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    job = db.get(Job, app_row.job_id)
    if not job:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    if user.id not in {app_row.worker_user_id, job.farmer_user_id}:
        raise AppError("FORBIDDEN_ROLE", status_code=status.HTTP_403_FORBIDDEN)

    if payload.action == "decline":
        app_row.status = "declined"
        log_event(db, user.id, "application", app_row.id, "declined", {})
        db.commit()
        return {"id": app_row.id, "status": app_row.status}

    if app_row.status == "confirmed":
        return {"id": app_row.id, "status": "confirmed", "idempotent": True}

    app_row.status = "accepted_by_worker"
    dispatch_notification(
        db,
        user_id=job.farmer_user_id,
        title_key="notif.worker_accepted.title",
        body_key="notif.worker_accepted.body",
        params={"job_id": job.id},
        is_important=True,
    )
    log_event(db, user.id, "application", app_row.id, "accepted", {})
    db.commit()
    return {"id": app_row.id, "status": app_row.status}


@bookings_router.post("/{job_or_booking_id}/confirm")
def confirm_booking(
    job_or_booking_id: str,
    payload: ConfirmBookingIn,
    user: User = Depends(require_roles(["farmer", "provider"])),
    db: Session = Depends(get_db),
) -> dict:
    """Confirm an accepted/invited application into a confirmed Booking (idempotent)."""
    booking = db.get(Booking, job_or_booking_id)
    job = db.get(Job, booking.job_id) if booking else db.get(Job, job_or_booking_id)
    if not job or job.farmer_user_id != user.id:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)

    if booking is None:
        booking = db.scalars(select(Booking).where(Booking.job_id == job.id)).first()
    if booking is None:
        booking = Booking(
            job_id=job.id,
            farmer_user_id=job.farmer_user_id,
            status="confirmed",
            workers_confirmed=0,
            workers_needed=job.workers_needed,
            exact_location_shared=True,
        )
        db.add(booking)
        db.flush()

    stmt = select(Application).where(Application.job_id == job.id)
    if payload.application_id:
        stmt = stmt.where(Application.id == payload.application_id)
    else:
        stmt = stmt.where(Application.status.in_(["accepted_by_worker", "invited"]))
    apps = db.scalars(stmt).all()

    for app_row in apps:
        if app_row.status == "confirmed":
            continue
        existing_bw = db.scalars(
            select(BookingWorker).where(
                BookingWorker.booking_id == booking.id,
                BookingWorker.worker_user_id == app_row.worker_user_id,
                BookingWorker.status == "confirmed",
            )
        ).first()
        if not existing_bw:
            db.add(
                BookingWorker(
                    booking_id=booking.id,
                    worker_user_id=app_row.worker_user_id,
                    group_id=app_row.group_id,
                    headcount=app_row.headcount,
                    role_slot=app_row.role_slot,
                    agreed_wage=job.wage_amount,
                    status="confirmed",
                )
            )
        app_row.status = "confirmed"
        worker = db.get(User, app_row.worker_user_id)
        dispatch_notification(
            db,
            user_id=app_row.worker_user_id,
            title_key="notif.booking_confirmed.title",
            body_key="notif.booking_confirmed.body",
            params={"job_id": job.id},
            is_important=True,
            phone=worker.phone if worker else None,
        )

    db.flush()
    _sync_booking_counts(db, booking, job)
    log_event(
        db,
        user.id,
        "booking",
        booking.id,
        "confirmed",
        {"workers_confirmed": booking.workers_confirmed, "workers_needed": booking.workers_needed},
    )
    db.commit()
    return {
        "booking_id": booking.id,
        "job_id": job.id,
        "status": booking.status,
        "workers_confirmed": booking.workers_confirmed,
        "workers_needed": booking.workers_needed,
    }


@bookings_router.post("/{booking_id}/cancel")
def cancel_booking(
    booking_id: str,
    payload: CancelBookingIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    booking = db.get(Booking, booking_id)
    if not booking:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    job = db.get(Job, booking.job_id)
    if not job:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)

    target_worker_id = payload.worker_user_id or (
        user.id if user.id != booking.farmer_user_id else None
    )
    if target_worker_id:
        bw = db.scalars(
            select(BookingWorker).where(
                BookingWorker.booking_id == booking.id,
                BookingWorker.worker_user_id == target_worker_id,
                BookingWorker.status == "confirmed",
            )
        ).first()
        if not bw:
            return {"booking_id": booking.id, "status": booking.status, "idempotent": True}
        bw.status = "cancelled"
        app_row = db.scalars(
            select(Application).where(
                Application.job_id == job.id,
                Application.worker_user_id == target_worker_id,
            )
        ).first()
        if app_row:
            app_row.status = "cancelled"
        _sync_booking_counts(db, booking, job)
        dispatch_notification(
            db,
            user_id=booking.farmer_user_id,
            title_key="notif.worker_cancelled.title",
            body_key="notif.worker_cancelled.body",
            params={"booking_id": booking.id, "job_id": job.id},
            is_important=True,
        )
        log_event(
            db,
            user.id,
            "booking",
            booking.id,
            "worker_cancelled",
            {"worker_user_id": target_worker_id, "reason": payload.reason},
        )
        db.commit()
        replacements = run_job_matching(db, job, exclude_user_ids={target_worker_id})
        return {
            "booking_id": booking.id,
            "status": booking.status,
            "workers_confirmed": booking.workers_confirmed,
            "workers_needed": booking.workers_needed,
            "replacement_suggestions": replacements["candidates"][:5],
        }

    # Whole booking cancelled by farmer
    if user.id != booking.farmer_user_id:
        raise AppError("FORBIDDEN_ROLE", status_code=status.HTTP_403_FORBIDDEN)
    booking.status = "cancelled"
    job.status = "cancelled"
    log_event(db, user.id, "booking", booking.id, "cancelled", {"reason": payload.reason})
    db.commit()
    return {"booking_id": booking.id, "status": "cancelled", "replacement_suggestions": []}


@bookings_router.post("/{booking_id}/replace")
def replace_booking_worker(
    booking_id: str,
    payload: ReplaceIn,
    farmer: User = Depends(require_roles(["farmer", "provider"])),
    db: Session = Depends(get_db),
) -> dict:
    booking = db.get(Booking, booking_id)
    if not booking or booking.farmer_user_id != farmer.id:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    job = db.get(Job, booking.job_id)
    if not job:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    rep_user = db.get(User, payload.replacement_worker_user_id)
    if not rep_user:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)

    if payload.cancelled_worker_user_id:
        old_bw = db.scalars(
            select(BookingWorker).where(
                BookingWorker.booking_id == booking.id,
                BookingWorker.worker_user_id == payload.cancelled_worker_user_id,
            )
        ).first()
        if old_bw:
            old_bw.status = "replaced"
            old_bw.replaced_by_user_id = rep_user.id

    app_row = Application(
        job_id=job.id,
        worker_user_id=rep_user.id,
        initiated_by="farmer",
        status="invited",
        headcount=payload.headcount,
    )
    db.add(app_row)
    db.flush()
    dispatch_notification(
        db,
        user_id=rep_user.id,
        title_key="notif.replacement_invite.title",
        body_key="notif.replacement_invite.body",
        params={"job_id": job.id, "wage": job.wage_amount},
        is_important=True,
        phone=rep_user.phone,
    )
    log_event(
        db,
        farmer.id,
        "booking",
        booking.id,
        "replacement_invited",
        {"replacement_user_id": rep_user.id},
    )
    db.commit()
    return {
        "ok": True,
        "booking_id": booking.id,
        "application_id": app_row.id,
        "invited_worker_user_id": rep_user.id,
    }


@bookings_router.get("")
def list_my_bookings(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    farmer_bks = db.scalars(
        select(Booking).where(Booking.farmer_user_id == user.id).order_by(Booking.created_at.desc())
    ).all()
    worker_bw_ids = db.scalars(
        select(BookingWorker.booking_id).where(BookingWorker.worker_user_id == user.id)
    ).all()
    worker_bks = (
        db.scalars(select(Booking).where(Booking.id.in_(worker_bw_ids))).all()
        if worker_bw_ids
        else []
    )
    by_id = {b.id: b for b in [*farmer_bks, *worker_bks]}

    out = []
    for b in by_id.values():
        job = db.get(Job, b.job_id)
        if not job:
            continue
        crop = db.get(Crop, job.crop_id)
        task = db.get(Task, job.task_id)
        loc = db.get(Location, job.location_id)
        farmer = db.get(User, b.farmer_user_id)
        bws = db.scalars(select(BookingWorker).where(BookingWorker.booking_id == b.id)).all()
        workers_list = []
        for bw in bws:
            wu = db.get(User, bw.worker_user_id)
            workers_list.append(
                {
                    "booking_worker_id": bw.id,
                    "worker_user_id": bw.worker_user_id,
                    "worker_name": wu.full_name if wu else "Worker",
                    "phone": wu.phone if (wu and b.status != "cancelled") else None,
                    "headcount": bw.headcount,
                    "agreed_wage": bw.agreed_wage,
                    "status": bw.status,
                }
            )
        out.append(
            {
                "id": b.id,
                "job_id": b.job_id,
                "status": b.status,
                "workers_confirmed": b.workers_confirmed,
                "workers_needed": b.workers_needed,
                "farmer_name": farmer.full_name if farmer else "Farmer",
                "farmer_phone": farmer.phone if farmer else None,
                "crop_code": crop.code if crop else "",
                "crop_name_kn": crop.name_kn if crop else "",
                "crop_name_en": crop.name_en if crop else "",
                "crop_name_hi": crop.name_hi if crop else "",
                "task_code": task.code if task else "",
                "task_name_kn": task.name_kn if task else "",
                "task_name_en": task.name_en if task else "",
                "task_name_hi": task.name_hi if task else "",
                "village": loc.village if loc else "Sullia",
                "lat": loc.lat if (loc and b.exact_location_shared) else None,
                "lng": loc.lng if (loc and b.exact_location_shared) else None,
                "start_date": job.start_date.isoformat(),
                "end_date": job.end_date.isoformat(),
                "wage_amount": job.wage_amount,
                "workers": workers_list,
            }
        )
    return out
