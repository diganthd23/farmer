# System Architecture — FarmConnect AI

## Block Diagram

```text
+-------------------------------------------------------------------+
|  Mobile-First PWA Frontend (Next.js 14+, TypeScript, Tailwind)    |
|  - 4-Tile Homes, Custom Crop/Task SVGs, 72px+ Mic Dock            |
|  - i18n (kn default, hi, en) + Noto Sans Kannada/Devanagari       |
|  - useVoice() & VoiceService (Web Speech API kn-IN/hi-IN/en-IN)   |
|  - Service Worker (Offline App Shell + Slow 3G Action Queue)      |
+---------------------------------+---------------------------------+
                                  | HTTPS REST JSON + JWT Bearer
                                  v
+-------------------------------------------------------------------+
|  FastAPI Backend (Python 3.10+, Pydantic v2, SQLAlchemy 2.x)      |
|  - /auth, /users, /catalog, /workers, /farmers, /equipment        |
|  - /jobs, /matching (7 Hard Filters + 100-pt Weighted Scorer)     |
|  - /applications, /bookings, /attendance, /wages, /reviews        |
|  - /voice/parse-intent (Rule/Keyword Dict + Optional LLM Flag)    |
|  - /weather (Open-Meteo Proxy) & /notifications (Mock SMS/WA)     |
|  - /admin (KPIs, Seasonal Demand Heat Map, Disputes, Audit Logs)  |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|  PostgreSQL 16 (Docker Compose) + Alembic Migrations              |
|  - 26+ Normalized Tables (is_simulated flag on demo data)         |
|  - Haversine distance in Python (PostGIS noted as future upgrade) |
+-------------------------------------------------------------------+
```

## Core Matching & Booking Flowchart

1. Farmer posts job (via one-shot voice sentence or step-by-step icon wizard).
2. Backend checks weather via Open-Meteo (gracefully falls back offline).
3. Matching Engine filters all workers through 7 mandatory hard rules (`available`, `skills`, `min_experience`, `license`, `equipment ability vs ownership`, `Haversine radius`, `active/verified`).
4. Eligible workers are scored `0–100` using configurable weights in `weights.yaml` / `matching_configs`.
5. Farmer invites top ranked workers/mukadam team → Worker accepts by voice/tap → Farmer confirms → Exact location & phone revealed → Daily Attendance → Wage Record → Voice-Read Receipt.
