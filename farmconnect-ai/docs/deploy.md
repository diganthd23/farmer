# Deploying FarmConnect AI

## Option A: One-Click Cloud Deployment on Render (PostgreSQL + FastAPI + Next.js)
This repository includes a root [render.yaml](../../render.yaml) Blueprint.
1. Push your latest commit to GitHub (`https://github.com/diganthd23/farmer`).
2. Open https://dashboard.render.com/blueprint/new and select the `diganthd23/farmer` repository.
3. Render automatically provisions:
   - `farmconnect-db` (Managed PostgreSQL)
   - `farmconnect-backend` (runs `alembic upgrade head`, seeds Sullia demo data, starts FastAPI)
   - `farmconnect-frontend` (Next.js PWA)
4. If Render assigns custom URL suffixes to the services, update `NEXT_PUBLIC_API_BASE_URL` on `farmconnect-frontend` and `CORS_ORIGINS` on `farmconnect-backend` to match.

## Option B: Vercel (Frontend) + Render/Railway (Backend + PostgreSQL)
1. Deploy `farmconnect-ai/frontend` on Vercel (root directory: `farmconnect-ai/frontend`).
2. Set `NEXT_PUBLIC_API_BASE_URL` in Vercel Environment Variables to your backend HTTPS URL.

## Option C: Docker Compose (Local or VPS)
```bash
cd farmconnect-ai
cp .env.example .env
docker compose up --build
```
