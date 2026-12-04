"""Localized agricultural catalogue ORM models."""

import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base, JSONType


def _uuid() -> str:
    return str(uuid.uuid4())


class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String(48), unique=True, index=True, nullable=False)
    icon_key: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(100), nullable=False)
    name_kn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(100), nullable=False)
    translations: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String(48), unique=True, index=True, nullable=False)
    icon_key: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(100), nullable=False)
    name_kn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(100), nullable=False)
    translations: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    safety_note_en: Mapped[str | None] = mapped_column(Text, nullable=True)
    safety_note_kn: Mapped[str | None] = mapped_column(Text, nullable=True)
    safety_note_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    default_min_experience_years: Mapped[int] = mapped_column(Integer, default=0)
    requires_license: Mapped[bool] = mapped_column(Boolean, default=False)
    required_license_type: Mapped[str | None] = mapped_column(String(48), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class CropTask(Base):
    __tablename__ = "crop_tasks"
    __table_args__ = (UniqueConstraint("crop_id", "task_id", name="uq_crop_task"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    crop_id: Mapped[str] = mapped_column(ForeignKey("crops.id", ondelete="CASCADE"), index=True)
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), index=True)


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String(48), unique=True, index=True, nullable=False)
    icon_key: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(100), nullable=False)
    name_kn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(100), nullable=False)
    translations: Mapped[dict | None] = mapped_column(JSONType, nullable=True)


class TaskRequiredSkill(Base):
    __tablename__ = "task_required_skills"
    __table_args__ = (UniqueConstraint("task_id", "skill_id", name="uq_task_skill"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), index=True)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    min_years_experience: Mapped[int] = mapped_column(Integer, default=0)


class EquipmentType(Base):
    __tablename__ = "equipment_types"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String(48), unique=True, index=True, nullable=False)
    icon_key: Mapped[str] = mapped_column(String(48), nullable=False)
    name_en: Mapped[str] = mapped_column(String(100), nullable=False)
    name_kn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(100), nullable=False)
    translations: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    requires_operator_license: Mapped[bool] = mapped_column(Boolean, default=False)
    license_type: Mapped[str | None] = mapped_column(String(48), nullable=True)


class TaskEquipmentRequirement(Base):
    __tablename__ = "task_equipment_requirements"
    __table_args__ = (UniqueConstraint("task_id", "equipment_type_id", name="uq_task_equip"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), index=True)
    equipment_type_id: Mapped[str] = mapped_column(
        ForeignKey("equipment_types.id", ondelete="CASCADE"), index=True
    )
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_operator: Mapped[bool] = mapped_column(Boolean, default=True)


class Translation(Base):
    __tablename__ = "translations"
    __table_args__ = (UniqueConstraint("lang", "key", name="uq_lang_key"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    lang: Mapped[str] = mapped_column(String(12), index=True, nullable=False)
    key: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
