"""Pydantic schemas for agricultural crops, tasks, skills, equipment, and locations."""

from pydantic import BaseModel, Field


class LocalizedCatalogItem(BaseModel):
    id: str
    code: str
    icon_key: str
    name: str
    name_en: str
    name_kn: str
    name_hi: str
    translations: dict | None = None


class TaskCatalogItem(LocalizedCatalogItem):
    safety_note: str | None = None
    safety_note_en: str | None = None
    safety_note_kn: str | None = None
    safety_note_hi: str | None = None
    default_min_experience_years: int = 0
    requires_license: bool = False
    required_license_type: str | None = None
    required_skill_codes: list[str] = Field(default_factory=list)
    equipment_codes: list[str] = Field(default_factory=list)


class EquipmentCatalogItem(LocalizedCatalogItem):
    requires_operator_license: bool = False
    license_type: str | None = None


class LocationOut(BaseModel):
    id: str
    village: str
    taluk: str
    district: str
    state: str
    lat: float
    lng: float
    name: str
    name_kn: str | None = None
    name_hi: str | None = None


class CatalogCreateIn(BaseModel):
    code: str = Field(..., min_length=2, max_length=48)
    icon_key: str = Field(..., min_length=2, max_length=48)
    name_en: str
    name_kn: str
    name_hi: str
    translations: dict | None = None
