# API Reference (FastAPI OpenAPI)

Interactive OpenAPI/Swagger UI is served at `/docs` and `/redoc`.

## Route Groups
- **Auth (`/auth`):** `POST /auth/request-otp`, `POST /auth/verify-otp`, `POST /auth/refresh`, `POST /auth/logout`
- **Users (`/users`):** `GET /users/me`, `PATCH /users/me`, `DELETE /users/me` (account & PII anonymization)
- **Catalogue (`/catalog`):** `GET /catalog/crops|tasks|skills|equipment|locations?lang=kn|hi|en`, `POST /catalog/crops` (admin)
- **Profiles (`/workers`, `/farmers`, `/equipment`, `/groups`):** `GET/PUT /workers/me`, `GET/PUT /farmers/me`, `GET /equipment/listings`, `PUT /equipment/my`, `GET/POST /groups`
- **Jobs & Matching (`/jobs`, `/workers`):** `POST /jobs`, `GET /jobs`, `GET /jobs/{id}`, `GET /jobs/{id}/matches`, `GET /workers/me/job-recommendations`
- **Applications & Bookings (`/jobs`, `/applications`, `/bookings`):** `POST /jobs/{id}/apply`, `POST /jobs/{id}/invite`, `GET /applications/my`, `POST /applications/{id}/respond`, `POST /bookings/{id}/confirm|cancel|replace`, `GET /bookings`
- **Operations (`/attendance`, `/wages`, `/reviews`, `/disputes`, `/notifications`):** `POST /attendance/mark`, `GET /bookings/{id}/attendance`, `POST /wages/record`, `PATCH /wages/{id}/status`, `GET /wages/my`, `POST /reviews`, `POST/GET /disputes`, `GET /notifications`
- **Voice & Weather (`/voice`, `/weather`):** `POST /voice/parse-intent`, `POST /voice/parse-number`, `GET /weather`
- **Admin (`/admin`):** `GET /admin/metrics`, `PATCH /admin/disputes/{id}`, `PATCH /admin/users/{id}/block`

## Error Envelope
Every error returns localized messages in `en`, `kn`, and `hi` plus a `next_step` key:
```json
{
  "error": {
    "code": "INVALID_OTP",
    "message": "ಕೋಡ್ ಹೊಂದಾಣಿಕೆಯಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    "messages": { "en": "...", "kn": "...", "hi": "..." },
    "next_step": "retry_otp"
  }
}
```
