"""Admin dashboard KPIs, seasonal labour demand aggregation, moderation, and audit events."""

import time
from collections import defaultdict

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import log_event, require_roles
from app.core.errors import AppError
from app.db.session import get_db
from app.models.catalog import Task
from app.models.job import Booking, BookingWorker, Job
from app.models.operations import Attendance, Dispute, EventLog, PaymentStatus, WageRecord
from app.models.user import User
from app.services.matching_adapter import run_job_matching

router = APIRouter(prefix="/admin", tags=["admin"])


class DisputeResolveIn(BaseModel):
    status: str
    admin_resolution: str | None = None


@router.get("/metrics")
def get_admin_metrics(
    _admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
) -> dict:
    jobs = db.scalars(select(Job)).all()
    bookings = db.scalars(select(Booking)).all()
    bws = db.scalars(select(BookingWorker)).all()
    att = db.scalars(select(Attendance)).all()
    wages = db.scalars(select(WageRecord)).all()
    pays = db.scalars(select(PaymentStatus)).all()
    disputes = db.scalars(select(Dispute).order_by(Dispute.created_at.desc())).all()
    events = db.scalars(select(EventLog).order_by(EventLog.created_at.desc()).limit(25)).all()
    tasks = {t.id: t for t in db.scalars(select(Task)).all()}
    users = db.scalars(select(User)).all()

    total_needed = sum(j.workers_needed for j in jobs) or 1
    total_confirmed = sum(b.workers_confirmed for b in bookings)
    fill_rate = round(min(1.0, total_confirmed / total_needed), 3)

    present_cnt = sum(1 for a in att if a.status in {"present", "half_day"})
    attendance_rate = round(present_cnt / len(att), 3) if att else 1.0

    cancelled_cnt = sum(1 for bw in bws if bw.status == "cancelled")
    cancellation_rate = round(cancelled_cnt / len(bws), 3) if bws else 0.0

    # Measure live rule-based match response time on first open job
    avg_match_ms = 0.0
    if jobs:
        t0 = time.perf_counter()
        run_job_matching(db, jobs[0])
        avg_match_ms = round((time.perf_counter() - t0) * 1000, 2)

    # Seasonal labour-demand heat map: task -> month (1..12) -> total workers_needed
    demand: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for j in jobs:
        t = tasks.get(j.task_id)
        t_code = t.code if t else "other"
        demand[t_code][j.start_date.month] += j.workers_needed

    demand_rows = [
        {
            "task_code": tc,
            "task_name_en": next((t.name_en for t in tasks.values() if t.code == tc), tc),
            "task_name_kn": next((t.name_kn for t in tasks.values() if t.code == tc), tc),
            "months": dict(months),
        }
        for tc, months in demand.items()
    ]

    paid_cnt = sum(1 for p in pays if p.status == "paid")

    return {
        "is_simulated": True,
        "kpis": {
            "total_users": len(users),
            "total_jobs": len(jobs),
            "open_jobs": sum(1 for j in jobs if j.status in {"open", "partially_filled"}),
            "confirmed_bookings": sum(1 for b in bookings if b.status in {"confirmed", "completed"}),
            "fill_rate": fill_rate,
            "attendance_rate": attendance_rate,
            "cancellation_rate": cancellation_rate,
            "avg_match_time_ms": avg_match_ms,
            "wage_records_total": len(wages),
            "wage_records_paid": paid_cnt,
            "open_disputes": sum(1 for d in disputes if d.status != "resolved"),
        },
        "seasonal_demand": demand_rows,
        "disputes": [
            {
                "id": d.id,
                "category": d.category,
                "description_text": d.description_text,
                "status": d.status,
                "admin_resolution": d.admin_resolution,
            }
            for d in disputes
        ],
        "recent_events": [
            {
                "id": e.id,
                "entity_type": e.entity_type,
                "action": e.action,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ],
    }


@router.patch("/disputes/{dispute_id}")
def resolve_dispute(
    dispute_id: str,
    payload: DisputeResolveIn,
    admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
) -> dict:
    d = db.get(Dispute, dispute_id)
    if not d:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    d.status = payload.status
    d.admin_resolution = payload.admin_resolution
    log_event(db, admin.id, "dispute", d.id, "updated", {"status": d.status})
    db.commit()
    return {"id": d.id, "status": d.status, "admin_resolution": d.admin_resolution}


@router.patch("/users/{user_id}/block")
def toggle_user_block(
    user_id: str,
    blocked: bool = True,
    admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
) -> dict:
    u = db.get(User, user_id)
    if not u:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    u.is_blocked = blocked
    log_event(db, admin.id, "user", u.id, "blocked" if blocked else "unblocked", {})
    db.commit()
    return {"user_id": u.id, "is_blocked": u.is_blocked}
