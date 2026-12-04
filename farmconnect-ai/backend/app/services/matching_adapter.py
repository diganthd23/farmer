"""Adapts ORM rows into pure matching engine inputs and executes DB-backed matching."""

from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.matching.engine import (
    JobRequirementInput,
    WorkerCandidateInput,
    load_weights,
    rank_candidates_for_job,
    rank_jobs_for_worker,
)
from app.models.capability import (
    Group,
    WorkerAvailability,
    WorkerEquipmentAbility,
    WorkerEquipmentOwnership,
    WorkerSkill,
)
from app.models.catalog import Crop, EquipmentType, Skill, Task
from app.models.job import Booking, BookingWorker, Job, JobEquipmentArrangement, JobRequirement
from app.models.operations import MatchingConfig
from app.models.user import Location, User, WorkerProfile


def _active_weights(db: Session) -> dict[str, int]:
    cfg = db.scalars(select(MatchingConfig).where(MatchingConfig.name == "default")).first()
    if cfg and isinstance(cfg.weights_json, dict):
        base = load_weights()
        for k, v in cfg.weights_json.items():
            if k in base:
                base[k] = int(v)
        return base
    return load_weights()


def _booked_dates_map(db: Session) -> dict[str, set[date]]:
    out: dict[str, set[date]] = {}
    rows = db.scalars(
        select(BookingWorker).where(BookingWorker.status.in_(["confirmed", "in_progress"]))
    ).all()
    bookings = {b.id: b for b in db.scalars(select(Booking)).all()}
    jobs = {j.id: j for j in db.scalars(select(Job)).all()}
    for bw in rows:
        bk = bookings.get(bw.booking_id)
        if not bk or bk.status in {"cancelled", "completed"}:
            continue
        job = jobs.get(bk.job_id)
        if not job:
            continue
        cur = job.start_date
        s = out.setdefault(bw.worker_user_id, set())
        while cur <= job.end_date:
            s.add(cur)
            cur += timedelta(days=1)
    return out


def _build_worker_input(
    db: Session,
    wp: WorkerProfile,
    user: User,
    locations: dict[str, Location],
    skills_by_id: dict[str, str],
    equip_by_id: dict[str, str],
    booked_dates: set[date],
) -> WorkerCandidateInput:
    loc = locations.get(wp.location_id) if wp.location_id else None
    w_skills = db.scalars(select(WorkerSkill).where(WorkerSkill.worker_id == wp.id)).all()
    w_abil = db.scalars(
        select(WorkerEquipmentAbility).where(WorkerEquipmentAbility.worker_id == wp.id)
    ).all()
    w_own = db.scalars(
        select(WorkerEquipmentOwnership).where(
            WorkerEquipmentOwnership.owner_user_id == user.id,
            WorkerEquipmentOwnership.owns_or_has_access.is_(True),
        )
    ).all()
    w_avail = db.scalars(
        select(WorkerAvailability).where(WorkerAvailability.worker_id == wp.id)
    ).all()
    grp = db.scalars(select(Group).where(Group.leader_user_id == user.id)).first()

    return WorkerCandidateInput(
        user_id=user.id,
        full_name=user.full_name,
        phone_verified=user.phone_verified,
        is_blocked=user.is_blocked or (user.deleted_at is not None),
        lat=loc.lat if loc else None,
        lng=loc.lng if loc else None,
        village=loc.village if loc else "Sullia",
        max_travel_km=wp.max_travel_km,
        preferred_wage_min=wp.preferred_wage_min,
        preferred_wage_max=wp.preferred_wage_max,
        years_experience_total=wp.years_experience_total,
        rating_avg=wp.rating_avg,
        rating_count=wp.rating_count,
        attendance_rate=wp.attendance_rate,
        is_mukadam=wp.is_mukadam,
        skills={
            skills_by_id[ws.skill_id]: ws.years_experience
            for ws in w_skills
            if ws.skill_id in skills_by_id
        },
        equipment_abilities={
            equip_by_id[wa.equipment_type_id]: {
                "can_operate": wa.can_operate,
                "license_type": wa.license_type,
            }
            for wa in w_abil
            if wa.equipment_type_id in equip_by_id
        },
        equipment_ownerships={
            equip_by_id[wo.equipment_type_id]
            for wo in w_own
            if wo.equipment_type_id in equip_by_id
        },
        available_ranges=[
            (av.start_date, av.end_date, av.weekly_days, av.is_available) for av in w_avail
        ],
        booked_dates=booked_dates,
        group_id=grp.id if grp else None,
        group_member_count=grp.member_count if grp else 1,
        is_simulated=user.is_simulated,
    )


def _build_job_input(
    db: Session,
    job: Job,
    locations: dict[str, Location],
    crops: dict[str, Crop],
    tasks: dict[str, Task],
    skills_by_id: dict[str, str],
    equip_by_id: dict[str, str],
) -> JobRequirementInput:
    loc = locations[job.location_id]
    crop = crops[job.crop_id]
    task = tasks[job.task_id]
    reqs = db.scalars(select(JobRequirement).where(JobRequirement.job_id == job.id)).all()
    eq_arrs = db.scalars(
        select(JobEquipmentArrangement).where(JobEquipmentArrangement.job_id == job.id)
    ).all()

    mandatory_skills: dict[str, int] = {}
    optional_skills: list[str] = []
    req_lic: str | None = task.required_license_type
    for r in reqs:
        scode = skills_by_id.get(r.skill_id)
        if not scode:
            continue
        if r.is_mandatory:
            mandatory_skills[scode] = r.min_years_experience
        else:
            optional_skills.append(scode)
        if r.required_license_type:
            req_lic = r.required_license_type

    arrangements = [
        {
            "equipment_code": equip_by_id[a.equipment_type_id],
            "arrangement": a.arrangement,
            "needs_operator": a.needs_operator,
        }
        for a in eq_arrs
        if a.equipment_type_id in equip_by_id
    ]

    return JobRequirementInput(
        job_id=job.id,
        crop_code=crop.code,
        task_code=task.code,
        lat=loc.lat,
        lng=loc.lng,
        village=loc.village,
        start_date=job.start_date,
        end_date=job.end_date,
        wage_amount=job.wage_amount,
        workers_needed=job.workers_needed,
        max_distance_km=job.max_distance_km,
        phone_verified_required=job.phone_verified_required,
        mandatory_skills=mandatory_skills,
        optional_skills=optional_skills,
        required_license_type=req_lic,
        equipment_arrangements=arrangements,
        role_slots=job.role_slots or [],
    )


def run_job_matching(
    db: Session, job: Job, exclude_user_ids: set[str] | None = None
) -> dict[str, Any]:
    locations = {loc.id: loc for loc in db.scalars(select(Location)).all()}
    crops = {c.id: c for c in db.scalars(select(Crop)).all()}
    tasks = {t.id: t for t in db.scalars(select(Task)).all()}
    skills_by_id = {s.id: s.code for s in db.scalars(select(Skill)).all()}
    equip_by_id = {e.id: e.code for e in db.scalars(select(EquipmentType)).all()}
    booked_map = _booked_dates_map(db)

    job_in = _build_job_input(db, job, locations, crops, tasks, skills_by_id, equip_by_id)
    workers_in: list[WorkerCandidateInput] = []
    for wp in db.scalars(select(WorkerProfile)).all():
        u = db.get(User, wp.user_id)
        if not u or u.deleted_at is not None or u.is_blocked:
            continue
        workers_in.append(
            _build_worker_input(
                db, wp, u, locations, skills_by_id, equip_by_id, booked_map.get(u.id, set())
            )
        )

    res = rank_candidates_for_job(
        workers_in, job_in, weights=_active_weights(db), exclude_user_ids=exclude_user_ids
    )
    res["candidates"] = [
        {
            "worker_user_id": c.worker_user_id,
            "full_name": c.full_name,
            "village": c.village,
            "distance_km": c.distance_km,
            "total_score": c.total_score,
            "breakdown": c.breakdown,
            "reasons": c.reasons,
            "uncertainty_flags": c.uncertainty_flags,
            "is_mukadam": c.is_mukadam,
            "group_id": c.group_id,
            "group_member_count": c.group_member_count,
            "rating_avg": c.rating_avg,
            "attendance_rate": c.attendance_rate,
            "phone_verified": c.phone_verified,
            "is_simulated": c.is_simulated,
        }
        for c in res["candidates"]
    ]
    return res


def run_worker_job_recommendations(db: Session, user: User) -> list[dict[str, Any]]:
    wp = db.scalars(select(WorkerProfile).where(WorkerProfile.user_id == user.id)).first()
    if not wp:
        return []
    locations = {loc.id: loc for loc in db.scalars(select(Location)).all()}
    crops = {c.id: c for c in db.scalars(select(Crop)).all()}
    tasks = {t.id: t for t in db.scalars(select(Task)).all()}
    skills_by_id = {s.id: s.code for s in db.scalars(select(Skill)).all()}
    equip_by_id = {e.id: e.code for e in db.scalars(select(EquipmentType)).all()}
    booked_map = _booked_dates_map(db)

    worker_in = _build_worker_input(
        db, wp, user, locations, skills_by_id, equip_by_id, booked_map.get(user.id, set())
    )
    open_jobs = db.scalars(
        select(Job).where(Job.status.in_(["open", "partially_filled"]))
    ).all()
    job_inputs = [
        _build_job_input(db, j, locations, crops, tasks, skills_by_id, equip_by_id)
        for j in open_jobs
    ]
    recs = rank_jobs_for_worker(worker_in, job_inputs, weights=_active_weights(db))
    jobs_by_id = {j.id: j for j in open_jobs}
    for rec in recs:
        j = jobs_by_id[rec["job_id"]]
        c = crops[j.crop_id]
        t = tasks[j.task_id]
        rec["crop_name_en"] = c.name_en
        rec["crop_name_kn"] = c.name_kn
        rec["crop_name_hi"] = c.name_hi
        rec["task_name_en"] = t.name_en
        rec["task_name_kn"] = t.name_kn
        rec["task_name_hi"] = t.name_hi
        rec["is_simulated"] = j.is_simulated
        rec["food_provided"] = j.food_provided
    return recs
