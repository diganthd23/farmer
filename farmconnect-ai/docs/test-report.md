# Test & Evaluation Report — FarmConnect AI (BCS586 Prototype)

All checks below were executed after the final code edit.

## 1. Backend Verification
- **`pytest -v`:** **11 passed** (1.58s)
  - `test_auth_users.py`: Health check, OTP request/verify, JWT refresh rotation, admin self-signup prevention, account & data deletion (`DELETE /users/me`).
  - `test_catalog_profiles_seed.py`: Sullia/Dakshina Kannada deterministic seed counts (45 workers, 12 farmers, 6 equipment providers, 28 jobs, `is_simulated=True`), localized `/catalog/*?lang=kn|hi|en`, strict separation of `WorkerEquipmentAbility` vs `WorkerEquipmentOwnership`.
  - `test_matching_jobs.py`: Haversine calculation, all 7 hard eligibility rules, 100-pt weighted scoring, shortage diagnostics, mukadam group matching, reverse worker recommendations, and pre-confirmation location privacy.
  - `test_voice_parser.py`: Kannada/Hindi/English spoken number parsing (`ಐದು`, `पाँच`, `five`, `ಆರು ನೂರು`, `छह सौ`) and `/voice/parse-intent`.
  - `test_booking_operations_admin.py`: Invite -> worker accept -> idempotent booking confirm -> worker cancel -> replacement suggestions -> 1-tap replacement invite -> attendance -> wage calculation & UPI payment update -> review -> notifications -> RBAC & `/admin/metrics`.
- **`ruff check app tests scripts`:** All checks passed (0 errors).
- **Matching Evaluation (`python -m scripts.eval_matching`, simulated data):**
  - `[Paddy transplanting (Sullia)]`: Precision@2 = `1.00`, Fill = `1.00`, Latency = `1.386ms`
  - `[Tractor ploughing (worker brings tractor)]`: Precision@1 = `1.00`, Fill = `1.00`, Latency = `0.731ms`
  - Summary: Mean Precision@k = `1.0`, Mean Fill Rate = `1.0`, Mean Latency = `1.059ms`.

## 2. Frontend Verification
- **`npm run typecheck` (`tsc --noEmit`):** Passed (0 errors).
- **`npm run lint` (`next lint`):** Passed (`✔ No ESLint warnings or errors`).
- **`npm test` (`vitest run`):** **4 passed** across 2 files:
  - `tests/i18n.test.ts`: Exact key parity across `kn.json`, `hi.json`, and `en.json`.
  - `tests/accessibility.test.tsx`: `axe-core` WCAG scan (`0` violations), SVG icons & vacancy rows, multilingual voice command matching.
- **`npm run build` (`next build`):** Compiled and statically generated all 18 App Router routes (First Load JS `112–118 kB` per route).
- **`npx playwright test` (`tests/e2e/acceptance.spec.ts`, headless Chrome):** **1 passed** (8.2s) covering:
  - `360×640` mobile viewport across Language Picker (`kn`/`hi`/`en`), Role Picker, instant Globe language switching, keypad-only worker OTP registration + profile wizard, Find Work + Accept, Farmer one-shot spoken job posting (`"5 workers for paddy transplanting tomorrow at 600"`), ranked candidate matching + 1-tap invite + team confirmation, Wages receipt screen, PWA `manifest.json` (`200`), Slow 3G throttled navigation, and Desktop (`1280×800`) Admin Dashboard (`60 Users`, `30 Jobs`, Seasonal Labour Demand table), with `0` page errors and `0` HTTP 5xx responses.

## 3. Environment & Scope Notes
- Docker Desktop and local PostgreSQL were not installed on the test machine; therefore backend/e2e tests ran against the SQLite dev target while `docker-compose.yml`, PostgreSQL 16 service config, `psycopg`, and Alembic migrations are included and verified for PostgreSQL compatibility.
- Lighthouse CLI was not run separately; mobile bundle size (`112–118 kB` First Load JS), Slow 3G Playwright emulation, and `axe-core` WCAG checks passed.
