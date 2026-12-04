"""Job posting, matching, worker recommendations, and weather endpoints."""

from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_optional_user, log_event, require_roles
from app.core.errors import AppError
from app.db.session import get_db
from app.models.catalog import Crop, EquipmentType, Skill, Task, TaskRequiredSkill
from app.models.job import Booking, Job, JobEquipmentArrangement, JobRequirement
from app.models.user import FarmerProfile, Location, User
from app.schemas.common import PaginatedResponse
from app.schemas.jobs import JobCreateIn, JobOut
from app.services.matching_adapter import run_job_matching, run_worker_job_recommendations
from app.services.weather import get_weather_for_date

jobs_router = APIRouter(prefix="/jobs", tags=["jobs"])
matching_router = APIRouter(tags=["matching"])
weather_router = APIRouter(prefix="/weather", tags=["weather"])


def _localize(obj, lang: str) -> str:
    if lang == "kn":
        return obj.name_kn
    if lang == "hi":
        return obj.name_hi
    return obj.name_en


def serialize_job(
    db: Session,
    job: Job,
    lang: str = "kn",
    reveal_exact_location: bool = False,
) -> JobOut:
    farmer = db.get(User, job.farmer_user_id)
    crop = db.get(Crop, job.crop_id)
    task = db.get(Task, job.task_id)
    loc = db.get(Location, job.location_id)
    bk = db.scalars(select(Booking).where(Booking.job_id == job.id)).first()
    equip_map = {e.id: e for e in db.scalars(select(EquipmentType)).all()}
    arrs = db.scalars(
        select(JobEquipmentArrangement).where(JobEquipmentArrangement.job_id == job.id)
    ).all()

    return JobOut(
        id=job.id,
        farmer_user_id=job.farmer_user_id,
        farmer_name=farmer.full_name if farmer else "Farmer",
        crop_code=crop.code if crop else "",
        crop_name=_localize(crop, lang) if crop else "",
        task_code=task.code if task else "",
        task_name=_localize(task, lang) if task else "",
        location_id=job.location_id,
        village=loc.village if loc else "Sullia",
        lat=loc.lat if (loc and reveal_exact_location) else None,
        lng=loc.lng if (loc and reveal_exact_location) else None,
        start_date=job.start_date,
        end_date=job.end_date,
        hours_per_day=job.hours_per_day,
        wage_type=job.wage_type,
        wage_amount=job.wage_amount,
        workers_needed=job.workers_needed,
        workers_filled=bk.workers_confirmed if bk else 0,
        max_distance_km=job.max_distance_km,
        food_provided=job.food_provided,
        accommodation_provided=job.accommodation_provided,
        status=job.status,
        is_simulated=job.is_simulated,
        equipment_arrangements=[
            {
                "equipment_code": equip_map[a.equipment_type_id].code,
                "arrangement": a.arrangement,
                "needs_operator": a.needs_operator,
            }
            for a in arrs
            if a.equipment_type_id in equip_map
        ],
        created_at=job.created_at,
    )


@jobs_router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateIn,
    lang: str = Query(default="kn"),
    farmer: User = Depends(require_roles(["farmer", "provider"])),
    db: Session = Depends(get_db),
) -> JobOut:
    crop = db.scalars(select(Crop).where(Crop.code == payload.crop_code)).first()
    task = db.scalars(select(Task).where(Task.code == payload.task_code)).first()
    if not crop or not task:
        raise AppError("VALIDATION_ERROR", status_code=status.HTTP_400_BAD_REQUEST)

    loc_id = payload.location_id
    if not loc_id:
        if payload.village and payload.lat is not None and payload.lng is not None:
            loc = Location(village=payload.village, lat=payload.lat, lng=payload.lng)
            db.add(loc)
            db.flush()
            loc_id = loc.id
        else:
            fp = db.scalars(
                select(FarmerProfile).where(FarmerProfile.user_id == farmer.id)
            ).first()
            loc_id = fp.location_id if fp and fp.location_id else None
            if not loc_id:
                first_loc = db.scalars(select(Location).limit(1)).first()
                loc_id = first_loc.id if first_loc else None
    if not loc_id:
        raise AppError("VALIDATION_ERROR", status_code=status.HTTP_400_BAD_REQUEST)

    end_date = payload.end_date or payload.start_date
    job = Job(
        farmer_user_id=farmer.id,
        crop_id=crop.id,
        task_id=task.id,
        location_id=loc_id,
        title_note=payload.title_note,
        start_date=payload.start_date,
        end_date=end_date,
        hours_per_day=payload.hours_per_day,
        wage_type=payload.wage_type,
        wage_amount=payload.wage_amount,
        workers_needed=payload.workers_needed,
        max_distance_km=payload.max_distance_km,
        food_provided=payload.food_provided,
        accommodation_provided=payload.accommodation_provided,
        phone_verified_required=payload.phone_verified_required,
        role_slots=payload.role_slots,
        status="open",
        is_simulated=False,
    )
    db.add(job)
    db.flush()

    req_skills = db.scalars(
        select(TaskRequiredSkill).where(TaskRequiredSkill.task_id == task.id)
    ).all()
    for rs in req_skills:
        db.add(
            JobRequirement(
                job_id=job.id,
                skill_id=rs.skill_id,
                is_mandatory=rs.is_mandatory,
                min_years_experience=rs.min_years_experience,
                required_license_type=task.required_license_type,
            )
        )
    # Fallback skill match by task code if TaskRequiredSkill empty
    if not req_skills:
        sk = db.scalars(select(Skill).where(Skill.code == task.code)).first()
        if sk:
            db.add(JobRequirement(job_id=job.id, skill_id=sk.id, is_mandatory=True))

    equip_by_code = {e.code: e.id for e in db.scalars(select(EquipmentType)).all()}
    for eq in payload.equipment_arrangements:
        eid = equip_by_code.get(eq.equipment_code)
        if eid:
            db.add(
                JobEquipmentArrangement(
                    job_id=job.id,
                    equipment_type_id=eid,
                    arrangement=eq.arrangement,
                    needs_operator=eq.needs_operator,
                )
            )

    log_event(db, farmer.id, "job", job.id, "created", {"crop": crop.code, "task": task.code})
    db.commit()
    db.refresh(job)
    return serialize_job(db, job, lang=lang, reveal_exact_location=True)


@jobs_router.get("", response_model=PaginatedResponse[JobOut])
def list_jobs(
    lang: str = Query(default="kn"),
    crop_code: str | None = Query(default=None),
    task_code: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    mine: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[JobOut]:
    stmt = select(Job).order_by(Job.created_at.desc())
    if crop_code:
        c = db.scalars(select(Crop).where(Crop.code == crop_code)).first()
        if c:
            stmt = stmt.where(Job.crop_id == c.id)
    if task_code:
        t = db.scalars(select(Task).where(Task.code == task_code)).first()
        if t:
            stmt = stmt.where(Job.task_id == t.id)
    if status_filter:
        stmt = stmt.where(Job.status == status_filter)
    if mine and current_user:
        stmt = stmt.where(Job.farmer_user_id == current_user.id)

    all_jobs = db.scalars(stmt).all()
    total = len(all_jobs)
    slice_jobs = all_jobs[(page - 1) * page_size : page * page_size]
    items = [
        serialize_job(
            db,
            j,
            lang=lang,
            reveal_exact_location=bool(current_user and current_user.id == j.farmer_user_id),
        )
        for j in slice_jobs
    ]
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@jobs_router.get("/{job_id}", response_model=JobOut)
def get_job(
    job_id: str,
    lang: str = Query(default="kn"),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> JobOut:
    job = db.get(Job, job_id)
    if not job:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    is_owner = bool(current_user and current_user.id == job.farmer_user_id)
    return serialize_job(db, job, lang=lang, reveal_exact_location=is_owner)


@jobs_router.get("/{job_id}/matches")
def get_job_matches(
    job_id: str,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    job = db.get(Job, job_id)
    if not job:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
    return run_job_matching(db, job)


@matching_router.get("/workers/me/job-recommendations")
def get_my_job_recommendations(
    user: User = Depends(require_roles(["worker", "provider"])),
    db: Session = Depends(get_db),
) -> dict:
    recs = run_worker_job_recommendations(db, user)
    return {"items": recs, "total": len(recs)}


@weather_router.get("")
async def weather_forecast(
    lat: float = Query(default=12.5646),
    lng: float = Query(default=75.3879),
    target_date: date = Query(default_factory=date.today),
) -> dict:
    return await get_weather_for_date(lat, lng, target_date)
