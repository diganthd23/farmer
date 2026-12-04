"""Localized catalogue endpoints (crops, tasks, skills, equipment, locations)."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import log_event, require_roles
from app.core.errors import AppError
from app.db.session import get_db
from app.models.catalog import (
    Crop,
    CropTask,
    EquipmentType,
    Skill,
    Task,
    TaskEquipmentRequirement,
    TaskRequiredSkill,
)
from app.models.user import Location, User
from app.schemas.catalog import (
    CatalogCreateIn,
    EquipmentCatalogItem,
    LocalizedCatalogItem,
    LocationOut,
    TaskCatalogItem,
)

router = APIRouter(prefix="/catalog", tags=["catalog"])


def pick_localized_name(item, lang: str) -> str:
    if item.translations and lang in item.translations:
        return str(item.translations[lang])
    if lang == "kn":
        return item.name_kn
    if lang == "hi":
        return item.name_hi
    return item.name_en


@router.get("/crops", response_model=list[LocalizedCatalogItem])
def list_crops(
    lang: str = Query(default="kn"),
    db: Session = Depends(get_db),
) -> list[LocalizedCatalogItem]:
    rows = db.scalars(select(Crop).where(Crop.is_active.is_(True)).order_by(Crop.name_en)).all()
    return [
        LocalizedCatalogItem(
            id=r.id,
            code=r.code,
            icon_key=r.icon_key,
            name=pick_localized_name(r, lang),
            name_en=r.name_en,
            name_kn=r.name_kn,
            name_hi=r.name_hi,
            translations=r.translations,
        )
        for r in rows
    ]


@router.post("/crops", response_model=LocalizedCatalogItem, status_code=status.HTTP_201_CREATED)
def create_crop(
    payload: CatalogCreateIn,
    admin: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
) -> LocalizedCatalogItem:
    existing = db.scalars(select(Crop).where(Crop.code == payload.code)).first()
    if existing:
        raise AppError("CONFLICT", status_code=status.HTTP_409_CONFLICT)
    crop = Crop(**payload.model_dump())
    db.add(crop)
    db.flush()
    log_event(db, admin.id, "crop", crop.id, "created", {"code": crop.code})
    db.commit()
    db.refresh(crop)
    return LocalizedCatalogItem(
        id=crop.id,
        code=crop.code,
        icon_key=crop.icon_key,
        name=crop.name_kn,
        name_en=crop.name_en,
        name_kn=crop.name_kn,
        name_hi=crop.name_hi,
        translations=crop.translations,
    )


@router.get("/tasks", response_model=list[TaskCatalogItem])
def list_tasks(
    lang: str = Query(default="kn"),
    crop_code: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TaskCatalogItem]:
    stmt = select(Task).where(Task.is_active.is_(True))
    if crop_code:
        crop = db.scalars(select(Crop).where(Crop.code == crop_code)).first()
        if crop:
            task_ids = db.scalars(
                select(CropTask.task_id).where(CropTask.crop_id == crop.id)
            ).all()
            if task_ids:
                stmt = stmt.where(Task.id.in_(task_ids))
    tasks = db.scalars(stmt.order_by(Task.name_en)).all()

    skills_by_id = {s.id: s.code for s in db.scalars(select(Skill)).all()}
    equip_by_id = {e.id: e.code for e in db.scalars(select(EquipmentType)).all()}
    req_skills = db.scalars(select(TaskRequiredSkill)).all()
    req_equip = db.scalars(select(TaskEquipmentRequirement)).all()

    out: list[TaskCatalogItem] = []
    for t in tasks:
        safety_map = {
            "kn": t.safety_note_kn,
            "hi": t.safety_note_hi,
            "en": t.safety_note_en,
        }
        out.append(
            TaskCatalogItem(
                id=t.id,
                code=t.code,
                icon_key=t.icon_key,
                name=pick_localized_name(t, lang),
                name_en=t.name_en,
                name_kn=t.name_kn,
                name_hi=t.name_hi,
                translations=t.translations,
                safety_note=safety_map.get(lang) or t.safety_note_en,
                safety_note_en=t.safety_note_en,
                safety_note_kn=t.safety_note_kn,
                safety_note_hi=t.safety_note_hi,
                default_min_experience_years=t.default_min_experience_years,
                requires_license=t.requires_license,
                required_license_type=t.required_license_type,
                required_skill_codes=[
                    skills_by_id[rs.skill_id]
                    for rs in req_skills
                    if rs.task_id == t.id and rs.skill_id in skills_by_id
                ],
                equipment_codes=[
                    equip_by_id[re.equipment_type_id]
                    for re in req_equip
                    if re.task_id == t.id and re.equipment_type_id in equip_by_id
                ],
            )
        )
    return out


@router.get("/skills", response_model=list[LocalizedCatalogItem])
def list_skills(
    lang: str = Query(default="kn"),
    db: Session = Depends(get_db),
) -> list[LocalizedCatalogItem]:
    rows = db.scalars(select(Skill).order_by(Skill.name_en)).all()
    return [
        LocalizedCatalogItem(
            id=r.id,
            code=r.code,
            icon_key=r.icon_key,
            name=pick_localized_name(r, lang),
            name_en=r.name_en,
            name_kn=r.name_kn,
            name_hi=r.name_hi,
            translations=r.translations,
        )
        for r in rows
    ]


@router.get("/equipment", response_model=list[EquipmentCatalogItem])
def list_equipment(
    lang: str = Query(default="kn"),
    db: Session = Depends(get_db),
) -> list[EquipmentCatalogItem]:
    rows = db.scalars(select(EquipmentType).order_by(EquipmentType.name_en)).all()
    return [
        EquipmentCatalogItem(
            id=r.id,
            code=r.code,
            icon_key=r.icon_key,
            name=pick_localized_name(r, lang),
            name_en=r.name_en,
            name_kn=r.name_kn,
            name_hi=r.name_hi,
            translations=r.translations,
            requires_operator_license=r.requires_operator_license,
            license_type=r.license_type,
        )
        for r in rows
    ]


@router.get("/locations", response_model=list[LocationOut])
def list_locations(
    lang: str = Query(default="kn"),
    db: Session = Depends(get_db),
) -> list[LocationOut]:
    rows = db.scalars(select(Location).order_by(Location.village)).all()
    out: list[LocationOut] = []
    for r in rows:
        name = (
            r.name_kn
            if lang == "kn" and r.name_kn
            else (r.name_hi if lang == "hi" and r.name_hi else r.village)
        )
        out.append(
            LocationOut(
                id=r.id,
                village=r.village,
                taluk=r.taluk,
                district=r.district,
                state=r.state,
                lat=r.lat,
                lng=r.lng,
                name=name,
                name_kn=r.name_kn,
                name_hi=r.name_hi,
            )
        )
    return out
