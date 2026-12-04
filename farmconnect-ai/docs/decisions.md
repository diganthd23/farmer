# Architecture & Engineering Decisions

1. **Primary DB + Local Dev Compatibility:** `docker-compose.yml` runs PostgreSQL 16 + Alembic migrations + FastAPI + Next.js. All SQLAlchemy models use cross-dialect `JSON().with_variant(JSONB(), "postgresql")` and string UUID keys so both PostgreSQL in Docker and local SQLite dev/CI runs execute identically.
2. **Pure Matching Module:** `backend/app/matching/engine.py` contains zero database dependencies so every eligibility rule and scoring weight can be unit-tested and explained line-by-line during viva.
3. **Haversine Distance vs PostGIS:** Haversine distance in Python keeps setup lightweight without spatial OS extensions; PostGIS `ST_DWithin` is straightforward to swap into `matching_adapter.py` for larger scale.
4. **Offline-Safe Indic Fonts:** Fonts load progressively via Google Fonts stylesheet with native OS Indic fallback (`Nirmala UI` / Android `Noto Sans Kannada`) so production `next build` succeeds even in offline environments.
5. **Privacy-First Location Reveal:** Public job listings and candidate searches show village name and approximate `distance_km` only; exact `lat`/`lng` and phone numbers are revealed only after booking confirmation.
6. **No Raw Audio Storage:** Voice transcripts are processed client-side (Web Speech API) or parsed into structured intents transiently; `voice_sessions` logs only length, confidence, and parsed fields.
