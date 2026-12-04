# Internationalization (i18n) Guide

Launch languages: **Kannada (`kn`, default)**, **Hindi (`hi`)**, **English (`en`)**.

## How to Add a New Language (e.g., Telugu `te`, Tamil `ta`, Malayalam `ml`, or Tulu `tcy`)
1. Copy `frontend/src/i18n/en.json` to `frontend/src/i18n/<lang>.json` (e.g. `tcy.json` using Kannada script).
2. Translate all string values, keeping sentences short and spoken-style (no technical jargon).
3. Register the new code, native label, and BCP-47 speech code in `frontend/src/i18n/index.ts` (`SupportedLang`, `LANGUAGES`, `TRANSLATIONS`).
4. Add the matching key-completeness check in `frontend/tests/i18n.test.ts` and run `npm test`.
5. For backend catalogues (`crops`, `tasks`, `skills`, `equipment`), populate the `translations` JSON column (`{"te": "...", "tcy": "..."}`); `pick_localized_name` automatically serves it when `?lang=te` is requested.
