"""Open-Meteo weather integration with graceful offline fallback."""

from datetime import date
from typing import Any

import httpx

from app.core.config import get_settings


async def get_weather_for_date(
    lat: float, lng: float, target_date: date
) -> dict[str, Any]:
    """Fetch simple daily weather icon & rain warning from Open-Meteo (no API key needed)."""
    settings = get_settings()
    params = {
        "latitude": lat,
        "longitude": lng,
        "daily": "precipitation_sum,precipitation_probability_max,temperature_2m_max,weathercode",
        "timezone": "Asia/Kolkata",
        "start_date": target_date.isoformat(),
        "end_date": target_date.isoformat(),
    }
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(settings.open_meteo_base_url, params=params)
            resp.raise_for_status()
            data = resp.json().get("daily", {})
            precip = float((data.get("precipitation_sum") or [0])[0] or 0)
            prob = int((data.get("precipitation_probability_max") or [0])[0] or 0)
            temp_max = (data.get("temperature_2m_max") or [None])[0]
            rain_warning = precip >= 10.0 or prob >= 60
            return {
                "date": target_date.isoformat(),
                "rain_warning": rain_warning,
                "precipitation_mm": precip,
                "rain_probability": prob,
                "temp_max_c": temp_max,
                "condition": "heavy_rain" if rain_warning else "clear",
                "reschedule_suggested": rain_warning,
                "offline_fallback": False,
            }
    except Exception:
        return {
            "date": target_date.isoformat(),
            "rain_warning": False,
            "precipitation_mm": None,
            "rain_probability": None,
            "temp_max_c": None,
            "condition": "unknown",
            "reschedule_suggested": False,
            "offline_fallback": True,
        }
