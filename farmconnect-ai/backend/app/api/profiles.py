"""Worker, Farmer, Equipment Provider, and Mukadam Group profile endpoints."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, log_event, require_roles
from app.core.errors import AppError
from app.db.session import get_db
from app.models.capability import (
    Group,
    GroupMember,
    WorkerAvailability,
    WorkerEquipmentAbility,
    WorkerEquipmentOwnership,
    WorkerSkill,
)
from app.models.catalog import EquipmentType, Skill
from app.models.user import FarmerProfile, Location, User, UserRole, WorkerProfile
from app.schemas.common import PaginatedResponse
from app.schemas.profiles import (
    EquipmentOwnershipIn,
    FarmerProfileOut,
    FarmerProfileUpsertIn,
    GroupCreateIn,
    GroupOut,
    WorkerProfileOut,
    WorkerProfileUpsertIn,
)

workers_router = APIRouter(prefix="/workers", tags=["workers"])
farmers_router = APIRouter(prefix="/farmers", tags=["farmers"])
equipment_router = APIRouter(prefix="/equipment", tags=["equipment"])
groups_router = APIRouter(prefix="/groups", tags=["groups"])


def _resolve_location(
    db: Session,
    location_id: str | None,
    village: str | None,
    lat: float | None,
    lng: float | None,
) -> str | None:
    if location_id:
        loc = db.get(Location, location_id)
        if not loc:
            raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND)
        return loc.id
    if village and lat is not None and lng is not None:
        loc = Location(village=village, lat=lat, lng=lng)
        db.add(loc)
        db.flush()
        return loc.id
    return None


def serialize_worker(db: Session, user: User, wp: WorkerProfile) -> WorkerProfileOut:
    loc = db.get(Location, wp.location_id) if wp.location_id else None
    skills_by_id = {s.id: s for s in db.scalars(select(Skill)).all()}
    equip_by_id = {e.id: e for e in db.scalars(select(EquipmentType)).all()}

    w_skills = db.scalars(select(WorkerSkill).where(WorkerSkill.worker_id == wp.id)).all()
    w_abil = db.scalars(
        select(WorkerEquipmentAbility).where(WorkerEquipmentAbility.worker_id == wp.id)
    ).all()
    w_own = db.scalars(
        select(WorkerEquipmentOwnership).where(WorkerEquipmentOwnership.owner_user_id == user.id)
    ).all()
    w_avail = db.scalars(
        select(WorkerAvailability).where(WorkerAvailability.worker_id == wp.id)
    ).all()

    return WorkerProfileOut(
        user_id=user.id,
        worker_profile_id=wp.id,
        full_name=user.full_name,
        avatar_icon=user.avatar_icon,
        phone_verified=user.phone_verified,
        is_simulated=user.is_simulated,
        location_id=wp.location_id,
        village=loc.village if loc else None,
        max_travel_km=wp.max_travel_km,
        preferred_wage_min=wp.preferred_wage_min,
        preferred_wage_max=wp.preferred_wage_max,
        wage_unit=wp.wage_unit,
        years_experience_total=wp.years_experience_total,
        is_mukadam=wp.is_mukadam,
        rating_avg=wp.rating_avg,
        rating_count=wp.rating_count,
        attendance_rate=wp.attendance_rate,
        skills=[
            {
                "skill_code": skills_by_id[ws.skill_id].code,
                "name_en": skills_by_id[ws.skill_id].name_en,
                "name_kn": skills_by_id[ws.skill_id].name_kn,
                "name_hi": skills_by_id[ws.skill_id].name_hi,
                "icon_key": skills_by_id[ws.skill_id].icon_key,
                "years_experience": ws.years_experience,
            }
            for ws in w_skills
            if ws.skill_id in skills_by_id
        ],
        equipment_abilities=[
            {
                "equipment_code": equip_by_id[wa.equipment_type_id].code,
                "name_en": equip_by_id[wa.equipment_type_id].name_en,
                "name_kn": equip_by_id[wa.equipment_type_id].name_kn,
                "name_hi": equip_by_id[wa.equipment_type_id].name_hi,
                "can_operate": wa.can_operate,
                "license_type": wa.license_type,
                "years_operating": wa.years_operating,
            }
            for wa in w_abil
            if wa.equipment_type_id in equip_by_id
        ],
        equipment_ownerships=[
            {
                "equipment_code": equip_by_id[wo.equipment_type_id].code,
                "name_en": equip_by_id[wo.equipment_type_id].name_en,
                "name_kn": equip_by_id[wo.equipment_type_id].name_kn,
                "name_hi": equip_by_id[wo.equipment_type_id].name_hi,
                "owns_or_has_access": wo.owns_or_has_access,
                "is_available_for_rent": wo.is_available_for_rent,
                "with_operator": wo.with_operator,
                "daily_rent_inr": wo.daily_rent_inr,
            }
            for wo in w_own
            if wo.equipment_type_id in equip_by_id
        ],
        availability=[
            {
                "id": av.id,
                "start_date": av.start_date.isoformat() if av.start_date else None,
                "end_date": av.end_date.isoformat() if av.end_date else None,
                "weekly_days": av.weekly_days,
                "is_available": av.is_available,
            }
            for av in w_avail
        ],
    )


@workers_router.get("/me", response_model=WorkerProfileOut)
def get_my_worker_profile(
    user: User = Depends(require_roles(["worker", "provider"])),
    db: Session = Depends(get_db),
) -> WorkerProfileOut:
    wp = db.scalars(select(WorkerProfile).where(WorkerProfile.user_id == user.id)).first()
    if not wp:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND, next_step="create_profile")
    return serialize_worker(db, user, wp)


@workers_router.put("/me", response_model=WorkerProfileOut)
def upsert_my_worker_profile(
    payload: WorkerProfileUpsertIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkerProfileOut:
    if not any(r.role == "worker" for r in user.roles):
        db.add(UserRole(user_id=user.id, role="worker"))
    if payload.full_name is not None:
        user.full_name = payload.full_name

    loc_id = _resolve_location(db, payload.location_id, payload.village, payload.lat, payload.lng)
    wp = db.scalars(select(WorkerProfile).where(WorkerProfile.user_id == user.id)).first()
    if wp is None:
        wp = WorkerProfile(user_id=user.id)
        db.add(wp)
        db.flush()

    if loc_id is not None:
        wp.location_id = loc_id
    wp.max_travel_km = payload.max_travel_km
    wp.preferred_wage_min = payload.preferred_wage_min
    wp.preferred_wage_max = payload.preferred_wage_max
    wp.wage_unit = payload.wage_unit
    wp.years_experience_total = payload.years_experience_total
    wp.is_mukadam = payload.is_mukadam
    wp.bio_note = payload.bio_note

    if payload.skills:
        for row in db.scalars(select(WorkerSkill).where(WorkerSkill.worker_id == wp.id)).all():
            db.delete(row)
        db.flush()
        skills_by_code = {s.code: s.id for s in db.scalars(select(Skill)).all()}
        for s_in in payload.skills:
            sid = skills_by_code.get(s_in.skill_code)
            if sid:
                db.add(
                    WorkerSkill(
                        worker_id=wp.id,
                        skill_id=sid,
                        years_experience=s_in.years_experience,
                    )
                )

    if payload.equipment_abilities:
        for row in db.scalars(
            select(WorkerEquipmentAbility).where(WorkerEquipmentAbility.worker_id == wp.id)
        ).all():
            db.delete(row)
        db.flush()
        equip_by_code = {e.code: e.id for e in db.scalars(select(EquipmentType)).all()}
        for ea in payload.equipment_abilities:
            eid = equip_by_code.get(ea.equipment_code)
            if eid:
                db.add(
                    WorkerEquipmentAbility(
                        worker_id=wp.id,
                        equipment_type_id=eid,
                        can_operate=ea.can_operate,
                        license_type=ea.license_type,
                        years_operating=ea.years_operating,
                    )
                )

    if payload.availability:
        for row in db.scalars(
            select(WorkerAvailability).where(WorkerAvailability.worker_id == wp.id)
        ).all():
            db.delete(row)
        db.flush()
        for av in payload.availability:
            db.add(
                WorkerAvailability(
                    worker_id=wp.id,
                    start_date=av.start_date,
                    end_date=av.end_date,
                    weekly_days=av.weekly_days,
                    is_available=av.is_available,
                )
            )

    log_event(db, user.id, "worker_profile", wp.id, "upserted", {})
    db.commit()
    db.refresh(user)
    db.refresh(wp)
    return serialize_worker(db, user, wp)


@workers_router.get("", response_model=PaginatedResponse[WorkerProfileOut])
def list_workers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[WorkerProfileOut]:
    all_wps = db.scalars(select(WorkerProfile)).all()
    total = len(all_wps)
    start = (page - 1) * page_size
    slice_wps = all_wps[start : start + page_size]
    items = []
    for wp in slice_wps:
        u = db.get(User, wp.user_id)
        if u and u.deleted_at is None and not u.is_blocked:
            items.append(serialize_worker(db, u, wp))
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@farmers_router.get("/me", response_model=FarmerProfileOut)
def get_my_farmer_profile(
    user: User = Depends(require_roles(["farmer", "provider"])),
    db: Session = Depends(get_db),
) -> FarmerProfileOut:
    fp = db.scalars(select(FarmerProfile).where(FarmerProfile.user_id == user.id)).first()
    if not fp:
        raise AppError("NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND, next_step="create_profile")
    loc = db.get(Location, fp.location_id) if fp.location_id else None
    return FarmerProfileOut(
        user_id=user.id,
        farmer_profile_id=fp.id,
        full_name=user.full_name,
        phone_verified=user.phone_verified,
        is_simulated=user.is_simulated,
        location_id=fp.location_id,
        village=loc.village if loc else None,
        farm_size_acres=fp.farm_size_acres,
        primary_crops=fp.primary_crops or [],
        rating_avg=fp.rating_avg,
    )


@farmers_router.put("/me", response_model=FarmerProfileOut)
def upsert_my_farmer_profile(
    payload: FarmerProfileUpsertIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmerProfileOut:
    if not any(r.role == "farmer" for r in user.roles):
        db.add(UserRole(user_id=user.id, role="farmer"))
    if payload.full_name is not None:
        user.full_name = payload.full_name

    loc_id = _resolve_location(db, payload.location_id, payload.village, payload.lat, payload.lng)
    fp = db.scalars(select(FarmerProfile).where(FarmerProfile.user_id == user.id)).first()
    if fp is None:
        fp = FarmerProfile(user_id=user.id)
        db.add(fp)
        db.flush()

    if loc_id is not None:
        fp.location_id = loc_id
    fp.farm_size_acres = payload.farm_size_acres
    fp.primary_crops = payload.primary_crops
    log_event(db, user.id, "farmer_profile", fp.id, "upserted", {})
    db.commit()
    db.refresh(user)
    db.refresh(fp)
    loc = db.get(Location, fp.location_id) if fp.location_id else None
    return FarmerProfileOut(
        user_id=user.id,
        farmer_profile_id=fp.id,
        full_name=user.full_name,
        phone_verified=user.phone_verified,
        is_simulated=user.is_simulated,
        location_id=fp.location_id,
        village=loc.village if loc else None,
        farm_size_acres=fp.farm_size_acres,
        primary_crops=fp.primary_crops or [],
        rating_avg=fp.rating_avg,
    )


@equipment_router.get("/listings")
def list_equipment_listings(
    equipment_code: str | None = Query(default=None),
    lang: str = Query(default="kn"),
    db: Session = Depends(get_db),
) -> list[dict]:
    equip_map = {e.id: e for e in db.scalars(select(EquipmentType)).all()}
    rows = db.scalars(
        select(WorkerEquipmentOwnership).where(
            WorkerEquipmentOwnership.owns_or_has_access.is_(True),
            WorkerEquipmentOwnership.is_available_for_rent.is_(True),
        )
    ).all()
    results = []
    for row in rows:
        eq = equip_map.get(row.equipment_type_id)
        if not eq:
            continue
        if equipment_code and eq.code != equipment_code:
            continue
        owner = db.get(User, row.owner_user_id)
        if not owner or owner.deleted_at is not None:
            continue
        wp = db.scalars(select(WorkerProfile).where(WorkerProfile.user_id == owner.id)).first()
        fp = db.scalars(select(FarmerProfile).where(FarmerProfile.user_id == owner.id)).first()
        loc_id = (wp.location_id if wp else None) or (fp.location_id if fp else None)
        loc = db.get(Location, loc_id) if loc_id else None
        results.append(
            {
                "id": row.id,
                "owner_user_id": owner.id,
                "owner_name": owner.full_name,
                "is_simulated": owner.is_simulated,
                "equipment_code": eq.code,
                "icon_key": eq.icon_key,
                "equipment_name": eq.name_kn if lang == "kn" else (eq.name_hi if lang == "hi" else eq.name_en),
                "with_operator": row.with_operator,
                "daily_rent_inr": row.daily_rent_inr,
                "village": loc.village if loc else "Sullia",
            }
        )
    return results


@equipment_router.put("/my")
def upsert_my_equipment_ownership(
    items: list[EquipmentOwnershipIn],
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if not any(r.role == "provider" for r in user.roles):
        db.add(UserRole(user_id=user.id, role="provider"))
    for row in db.scalars(
        select(WorkerEquipmentOwnership).where(WorkerEquipmentOwnership.owner_user_id == user.id)
    ).all():
        db.delete(row)
    db.flush()
    equip_by_code = {e.code: e.id for e in db.scalars(select(EquipmentType)).all()}
    saved = 0
    for item in items:
        eid = equip_by_code.get(item.equipment_code)
        if eid:
            db.add(
                WorkerEquipmentOwnership(
                    owner_user_id=user.id,
                    equipment_type_id=eid,
                    owns_or_has_access=item.owns_or_has_access,
                    is_available_for_rent=item.is_available_for_rent,
                    with_operator=item.with_operator,
                    daily_rent_inr=item.daily_rent_inr,
                    condition_note=item.condition_note,
                )
            )
            saved += 1
    log_event(db, user.id, "equipment_ownership", user.id, "updated", {"count": saved})
    db.commit()
    return {"ok": True, "saved": saved}


@groups_router.get("", response_model=list[GroupOut])
def list_groups(db: Session = Depends(get_db)) -> list[GroupOut]:
    groups = db.scalars(select(Group)).all()
    out: list[GroupOut] = []
    for g in groups:
        leader = db.get(User, g.leader_user_id)
        members = db.scalars(select(GroupMember).where(GroupMember.group_id == g.id)).all()
        out.append(
            GroupOut(
                id=g.id,
                leader_user_id=g.leader_user_id,
                leader_name=leader.full_name if leader else "Leader",
                name=g.name,
                member_count=g.member_count,
                primary_skill_codes=g.primary_skill_codes or [],
                members=[{"name": m.member_name, "role_tag": m.role_tag} for m in members],
                is_simulated=g.is_simulated,
            )
        )
    return out


@groups_router.post("", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreateIn,
    user: User = Depends(require_roles(["worker", "provider"])),
    db: Session = Depends(get_db),
) -> GroupOut:
    wp = db.scalars(select(WorkerProfile).where(WorkerProfile.user_id == user.id)).first()
    if wp:
        wp.is_mukadam = True
    grp = Group(
        leader_user_id=user.id,
        name=payload.name,
        member_count=max(1, len(payload.member_names)),
        primary_skill_codes=payload.primary_skill_codes,
    )
    db.add(grp)
    db.flush()
    members_out = []
    for m_name in payload.member_names:
        gm = GroupMember(group_id=grp.id, member_name=m_name, role_tag="worker")
        db.add(gm)
        members_out.append({"name": m_name, "role_tag": "worker"})
    log_event(db, user.id, "group", grp.id, "created", {"member_count": grp.member_count})
    db.commit()
    return GroupOut(
        id=grp.id,
        leader_user_id=user.id,
        leader_name=user.full_name,
        name=grp.name,
        member_count=grp.member_count,
        primary_skill_codes=grp.primary_skill_codes or [],
        members=members_out,
        is_simulated=grp.is_simulated,
    )
