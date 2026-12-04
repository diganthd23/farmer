# FarmConnect AI

**Voice-First, Local-Language-First, Icon-First Agricultural Labour & Equipment Platform**  
*Dept. of CSE, KVGCE Sullia — Course BCS586 (Prototype)*

FarmConnect AI connects farmers with agricultural workers, equipment operators, and tool/machinery providers—designed specifically for users with limited formal literacy or smartphone experience.

## Key Design Pillars
1. **Voice-First:** Persistent 72px+ bottom-center microphone button on every screen (`kn-IN`, `hi-IN`, `en-IN`), speaker read-aloud buttons, auto-read mode, and multilingual spoken-number & intent parsing (`/voice/parse-intent`).
2. **Local-Language First:** Kannada (`kn`) default, Hindi (`hi`), and English (`en`) included; extensible JSON i18n bundles ready for Telugu, Tamil, Malayalam, and Tulu.
3. **Icon-First:** ≥ 64×64px primary tap targets, custom crop/task/equipment SVGs, colour always paired with shape/icon, 4-tile pictorial homes, and Low-Literacy + Sunlight-Contrast modes.

> **Translation Review Note:** Machine-assisted translations in `frontend/src/i18n/` and seeded database labels must be reviewed by native speakers before field deployment. See [docs/translation-review.md](docs/translation-review.md).

> **Simulated Data Notice:** Seeded workers, farmers, equipment listings, and jobs are marked `is_simulated = true` and labelled `"Demo data"` in the UI.

## Quick Start (< 10 Minutes with Docker Compose)

```bash
cp .env.example .env
docker compose up --build
```

- **Frontend (PWA):** http://localhost:3000  
- **Backend API (OpenAPI Docs):** http://localhost:8000/docs  
- **PostgreSQL 16:** `localhost:5432` (`farmconnect` / `farmconnect_dev`)

### Local Development (Without Docker)
1. **Backend:**
   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
   pip install -r requirements.txt
   alembic upgrade head
   python -m app.db.seed
   uvicorn app.main:app --reload --port 8000
   ```
2. **Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Testing & Linting
```bash
# Backend
cd backend && pytest && ruff check app tests

# Frontend
cd frontend && npm run typecheck && npm run lint && npm test
```

## Documentation Index
- [Architecture](docs/architecture.md)
- [Matching Rules](docs/matching-rules.md) & [Matching Evaluation](docs/matching-eval.md)
- [API Reference](docs/api.md)
- [Voice Design](docs/voice-design.md)
- [i18n Guide](docs/i18n-guide.md) & [Translation Review Checklist](docs/translation-review.md)
- [Accessibility Guide](docs/accessibility.md)
- [Usability Test Kit (Kannada)](docs/usability-test-kit.md)
- [Known Limitations](docs/limitations.md) & [Design Decisions](docs/decisions.md)
- [Test Report](docs/test-report.md)
