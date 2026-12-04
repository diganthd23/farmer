"""Attendance, wage records, payment status, reviews, disputes, and notifications."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, log_event, require_roles
from app.core.errors import AppError
from app.core.security import utcnow
from app.db.session import get_db
from app.models.catalog import Crop, Task
from app.models.job import Booking, BookingWorker, Job
from app.models.operations import (
    Attendance,
    Dispute,
    Notification,
    PaymentStatus,
    Review,
    WageRecord,
)
from app.models.user import User, WorkerProfile
from app.services.notifications import dispatch_notification

attendance_router = APIRouter(tags=["attendance"])
wages_router = APIRouter(prefix="/wages", tags=["wages"])
reviews_router = APIRouter(prefix="/reviews", tags=["reviews"])
disputes_router = APIRouter(prefix="/disputes", tags=["disputes"])
notifications_router = APIRouter(prefix="/notifications", tags=["notifications"])


class AttendanceEntryIn(BaseModel):
    booking_worker_id: str
    status: Literal["present", "absent", "half_day", "disputed"] = "present"
    lat: float | None = None
    lng: float | None = None
    dispute_note: str | None = None


class AttendanceMarkIn(BaseModel):
    booking_id: str
    work_date: date
    entries: list[AttendanceEntryIn]


class WageRecordIn(BaseModel):
    booking_id: str
    worker_user_id: str
    days_worked: float = Field(default=1.0, gt=0, le=90)
    advance_paid: int = Field(default=0, ge=0, le=500000)


class WageStatusUpdateIn(BaseModel):
    status: Literal["paid", "unpaid"]
    payment_method_note: Literal["cash", "upi"] = "cash"


class ReviewCreateIn(BaseModel):
    booking_id: str
    target_user_id: str
    is_positive: bool = True
    voice_note_text: str | None = None


class DisputeCreateIn(BaseModel):
    booking_id: str | None = None
    category: Literal["wage_delay", "attendance_mismatch", "safety", "behavior", "other"]
    description_text: str | None = None


@attendance_router.post("/attendance/mark")
def mark_attendance(
    payload: AttendanceMarkIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    booking = db.get(Booking, payload.booking_id)
    if not booking:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    is_farmer = user.id == booking.farmer_user_id
    role_tag = "farmer" if is_farmer else "worker"

    saved = 0
    for entry in payload.entries:
        bw = db.get(BookingWorker, entry.booking_worker_id)
        if not bw or bw.booking_id != booking.id:
            continue
        if not is_farmer and bw.worker_user_id != user.id:
            raise AppError("FORBIDDEN_ROLE", status_code=status.HTTP_403_FORBIDDEN)

        existing = db.scalars(
            select(Attendance).where(
                Attendance.booking_worker_id == bw.id,
                Attendance.work_date == payload.work_date,
            )
        ).first()
        if existing:
            existing.status = entry.status
            existing.dispute_note = entry.dispute_note
            if not is_farmer:
                existing.worker_self_checkin_at = utcnow()
                existing.checkin_lat = entry.lat
                existing.checkin_lng = entry.lng
        else:
            db.add(
                Attendance(
                    booking_id=booking.id,
                    booking_worker_id=bw.id,
                    worker_user_id=bw.worker_user_id,
                    work_date=payload.work_date,
                    status=entry.status,
                    marked_by_user_id=user.id,
                    marked_by_role=role_tag,
                    worker_self_checkin_at=None if is_farmer else utcnow(),
                    checkin_lat=entry.lat,
                    checkin_lng=entry.lng,
                    dispute_note=entry.dispute_note,
                )
            )
        saved += 1

    log_event(db, user.id, "attendance", booking.id, "marked", {"count": saved, "by": role_tag})
    db.commit()
    return {"ok": True, "saved": saved}


@attendance_router.get("/bookings/{booking_id}/attendance")
def get_booking_attendance(
    booking_id: str,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(Attendance)
        .where(Attendance.booking_id == booking_id)
        .order_by(Attendance.work_date.desc())
    ).all()
    out = []
    for r in rows:
        w = db.get(User, r.worker_user_id)
        out.append(
            {
                "id": r.id,
                "booking_worker_id": r.booking_worker_id,
                "worker_user_id": r.worker_user_id,
                "worker_name": w.full_name if w else "Worker",
                "work_date": r.work_date.isoformat(),
                "status": r.status,
                "marked_by_role": r.marked_by_role,
                "dispute_note": r.dispute_note,
            }
        )
    return out


@wages_router.post("/record", status_code=status.HTTP_201_CREATED)
def record_wage(
    payload: WageRecordIn,
    farmer: User = Depends(require_roles(["farmer", "provider"])),
    db: Session = Depends(get_db),
) -> dict:
    booking = db.get(Booking, payload.booking_id)
    if not booking or booking.farmer_user_id != farmer.id:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    bw = db.scalars(
        select(BookingWorker).where(
            BookingWorker.booking_id == booking.id,
            BookingWorker.worker_user_id == payload.worker_user_id,
        )
    ).first()
    agreed = bw.agreed_wage if bw else 600
    total_due = max(0, round(agreed * payload.days_worked) - payload.advance_paid)

    wr = WageRecord(
        booking_id=booking.id,
        worker_user_id=payload.worker_user_id,
        farmer_user_id=farmer.id,
        agreed_wage=agreed,
        days_worked=payload.days_worked,
        advance_paid=payload.advance_paid,
        total_due=total_due,
    )
    db.add(wr)
    db.flush()
    ps = PaymentStatus(wage_record_id=wr.id, status="unpaid", payment_method_note="cash")
    db.add(ps)
    dispatch_notification(
        db,
        user_id=payload.worker_user_id,
        title_key="notif.wage_recorded.title",
        body_key="notif.wage_recorded.body",
        params={"total_due": total_due},
        is_important=True,
    )
    log_event(db, farmer.id, "wage_record", wr.id, "created", {"total_due": total_due})
    db.commit()
    return {
        "id": wr.id,
        "booking_id": wr.booking_id,
        "agreed_wage": wr.agreed_wage,
        "days_worked": wr.days_worked,
        "advance_paid": wr.advance_paid,
        "total_due": wr.total_due,
        "payment_status": ps.status,
        "payment_method_note": ps.payment_method_note,
    }


@wages_router.patch("/{wage_id}/status")
def update_wage_status(
    wage_id: str,
    payload: WageStatusUpdateIn,
    farmer: User = Depends(require_roles(["farmer", "provider"])),
    db: Session = Depends(get_db),
) -> dict:
    wr = db.get(WageRecord, wage_id)
    if not wr or wr.farmer_user_id != farmer.id:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    ps = db.scalars(select(PaymentStatus).where(PaymentStatus.wage_record_id == wr.id)).first()
    if not ps:
        ps = PaymentStatus(wage_record_id=wr.id)
        db.add(ps)
    ps.status = payload.status
    ps.payment_method_note = payload.payment_method_note
    ps.paid_at = utcnow() if payload.status == "paid" else None
    ps.recorded_by_user_id = farmer.id

    dispatch_notification(
        db,
        user_id=wr.worker_user_id,
        title_key="notif.payment_updated.title",
        body_key="notif.payment_updated.body",
        params={"status": payload.status, "amount": wr.total_due},
        is_important=True,
    )
    log_event(db, farmer.id, "wage_record", wr.id, "payment_status_updated", {"status": payload.status})
    db.commit()
    return {
        "id": wr.id,
        "status": ps.status,
        "payment_method_note": ps.payment_method_note,
        "total_due": wr.total_due,
    }


@wages_router.get("/my")
def my_wages(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    records = db.scalars(
        select(WageRecord)
        .where((WageRecord.worker_user_id == user.id) | (WageRecord.farmer_user_id == user.id))
        .order_by(WageRecord.created_at.desc())
    ).all()
    out = []
    for wr in records:
        ps = db.scalars(select(PaymentStatus).where(PaymentStatus.wage_record_id == wr.id)).first()
        bk = db.get(Booking, wr.booking_id)
        job = db.get(Job, bk.job_id) if bk else None
        crop = db.get(Crop, job.crop_id) if job else None
        task = db.get(Task, job.task_id) if job else None
        worker = db.get(User, wr.worker_user_id)
        farmer = db.get(User, wr.farmer_user_id)
        out.append(
            {
                "id": wr.id,
                "booking_id": wr.booking_id,
                "worker_user_id": wr.worker_user_id,
                "worker_name": worker.full_name if worker else "Worker",
                "farmer_user_id": wr.farmer_user_id,
                "farmer_name": farmer.full_name if farmer else "Farmer",
                "crop_name_kn": crop.name_kn if crop else "",
                "crop_name_en": crop.name_en if crop else "",
                "crop_name_hi": crop.name_hi if crop else "",
                "task_name_kn": task.name_kn if task else "",
                "task_name_en": task.name_en if task else "",
                "task_name_hi": task.name_hi if task else "",
                "agreed_wage": wr.agreed_wage,
                "days_worked": wr.days_worked,
                "advance_paid": wr.advance_paid,
                "total_due": wr.total_due,
                "payment_status": ps.status if ps else "unpaid",
                "payment_method_note": ps.payment_method_note if ps else "cash",
                "manual_note": "No online gateway; cash/UPI recorded manually.",
            }
        )
    return out


@reviews_router.post("", status_code=status.HTTP_201_CREATED)
def create_review(
    payload: ReviewCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rev = Review(
        booking_id=payload.booking_id,
        reviewer_user_id=user.id,
        target_user_id=payload.target_user_id,
        is_positive=payload.is_positive,
        voice_note_text=payload.voice_note_text,
    )
    db.add(rev)
    db.flush()
    wp = db.scalars(select(WorkerProfile).where(WorkerProfile.user_id == payload.target_user_id)).first()
    if wp:
        score = 5.0 if payload.is_positive else 2.5
        total_pts = (wp.rating_avg * wp.rating_count) + score
        wp.rating_count += 1
        wp.rating_avg = round(total_pts / wp.rating_count, 2)
    log_event(db, user.id, "review", rev.id, "created", {"is_positive": payload.is_positive})
    db.commit()
    return {"id": rev.id, "is_positive": rev.is_positive}


@disputes_router.post("", status_code=status.HTTP_201_CREATED)
def create_dispute(
    payload: DisputeCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    d = Dispute(
        booking_id=payload.booking_id,
        reporter_user_id=user.id,
        category=payload.category,
        description_text=payload.description_text,
    )
    db.add(d)
    db.flush()
    log_event(db, user.id, "dispute", d.id, "opened", {"category": d.category})
    db.commit()
    return {"id": d.id, "status": d.status, "category": d.category}


@disputes_router.get("")
def list_disputes(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    is_admin = any(r.role == "admin" for r in user.roles)
    stmt = select(Dispute).order_by(Dispute.created_at.desc())
    if not is_admin:
        stmt = stmt.where(Dispute.reporter_user_id == user.id)
    rows = db.scalars(stmt).all()
    return [
        {
            "id": r.id,
            "booking_id": r.booking_id,
            "category": r.category,
            "description_text": r.description_text,
            "status": r.status,
            "admin_resolution": r.admin_resolution,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@notifications_router.get("")
def list_notifications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            "id": r.id,
            "title_key": r.title_key,
            "body_key": r.body_key,
            "params": r.params_json or {},
            "is_important": r.is_important,
            "read": r.read_at is not None,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@notifications_router.post("/{notif_id}/read")
def mark_notification_read(
    notif_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    row = db.get(Notification, notif_id)
    if row and row.user_id == user.id:
        row.read_at = utcnow()
        db.commit()
    return {"ok": True}
