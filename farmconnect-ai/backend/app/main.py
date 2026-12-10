"""FastAPI application entrypoint for FarmConnect AI."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, auth, bookings, catalog, jobs, operations, profiles, users, voice
from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

settings = get_settings()

app = FastAPI(
    title="FarmConnect AI API",
    version="0.1.0",
    description=(
        "Accessible, voice-first, local-language-first agricultural labour & equipment "
        "matching platform prototype (Dept. of CSE, KVGCE Sullia - BCS586)."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=("*" not in settings.cors_origin_list),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppError, app_error_handler)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(catalog.router)
app.include_router(profiles.workers_router)
app.include_router(profiles.farmers_router)
app.include_router(profiles.equipment_router)
app.include_router(profiles.groups_router)
app.include_router(jobs.jobs_router)
app.include_router(jobs.matching_router)
app.include_router(jobs.weather_router)
app.include_router(voice.router)
app.include_router(bookings.applications_router)
app.include_router(bookings.bookings_router)
app.include_router(operations.attendance_router)
app.include_router(operations.wages_router)
app.include_router(operations.reviews_router)
app.include_router(operations.disputes_router)
app.include_router(operations.notifications_router)
app.include_router(admin.router)


@app.get("/health", tags=["health"])
def health_check() -> dict:
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}
