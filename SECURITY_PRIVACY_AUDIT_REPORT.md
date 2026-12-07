# SMART FARM AI — Security, Privacy, Accessibility & Performance Audit Report

**Project:** SMART FARM AI — AI-Based Smart Crop Recommendation and Farmer Assistance System  
**Workspace:** `e:/AI&DS Mini project`  
**Audit Date:** 2026-12-03  

> **Scope & Verification Notice:** All fixes documented below as **Fixed** were implemented in source code and verified via automated pytest runs (`123 passed`, `0` failed after the final edit; `106 passed` and `65 passed` across earlier suites). Remaining architectural gaps or external dependencies (such as live third-party CVE feed scanning via `pip-audit` or interactive screen-reader testing on physical mobile devices) are explicitly listed under **Remaining Vulnerabilities & Limitations** without claiming legal compliance or external security certification.

---

## 1. Security Issues Discovered

1. **Private Farmer Data Leak & ValueError Crash in `/api/history` (`routes/farmer.py`) [FIXED]:**
   - Unauthenticated or non-farmer callers received `PredictionHistory.query.all()`, exposing registered farmers' names, districts, locations, and soil records, while malformed `?limit=abc` caused unhandled `ValueError`.
2. **Broken Ownership / IDOR on `delete_recommendation` & `view_report` (`routes/farmer.py`) [FIXED]:**
   - `record.user_id is not None and record.user_id != current_user.id` allowed any authenticated user to delete unowned (`user_id=None`) records, and admin status checked `hasattr(current_user, 'role')` instead of `isinstance(current_user, AdminUser)`.
3. **Raw Image Upload Saves Bypassing PIL Verification & EXIF/GPS Stripping (`routes/disease.py`, `routes/farm_management.py`, `routes/agri_partnerships.py`) [FIXED]:**
   - Leaf uploads, disease consultation images, plot activity photos, and partnership expert photos were written directly via `.save()`, preserving embedded EXIF GPS metadata and lacking pixel-level validation against disguised polyglot payloads.
4. **Stored XSS Sink in Fallback Template (`templates/pilot_program_detail.html`) [FIXED]:**
   - `{{ program.objectives | replace('\n', '<br>') | safe }}` rendered raw HTML without escaping.
5. **Missing Authentication Rate Limiting (`routes/auth.py`, `routes/admin.py`, `routes/marketplace.py`) [FIXED]:**
   - Farmer login, password reset, admin login, and buyer login lacked brute-force rate limiting.
6. **Weak Minimum Password Policy (6 chars) (`routes/auth.py`, `routes/farmer.py`) [FIXED]:**
   - Password checks accepted short or single-class 6-character strings.
7. **Wildcard CORS (`app.py`), Missing Global `MAX_CONTENT_LENGTH` (`config.py`), Missing Security Headers (`Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cache-Control: no-store` on private routes), & Missing `413`/`429` Handlers (`app.py`) [FIXED]:**
   - `/api/*` allowed `origins: "*"` globally; uploads lacked an app-level `MAX_CONTENT_LENGTH` bound; billing invoice PDF errors flashed raw exception messages (`routes/billing.py`).
8. **Remaining / Architectural Items [UNRESOLVED / PARTIALLY FIXED]:**
   - **In-Memory Rate Limiter Scope:** `SlidingWindowRateLimiter` in `utils/security.py` is process-local (in-memory); multi-worker deployments should back it with Redis/shared store.
   - **Content Security Policy (CSP) & Fallback `SECRET_KEY`:** `ProductionConfig` relies on `.env` providing `SECRET_KEY` (runtime warning added); strict inline-script-free `Content-Security-Policy` was not added because multiple Bootstrap/Chart.js templates rely on inline `<script>` blocks.
   - **Dependency CVE Audit:** `pip list` installed package versions were recorded (e.g., `Flask==3.1.3`, `Werkzeug==3.1.9`, `Jinja2==3.1.6`, `SQLAlchemy==2.1.9`, `pillow==13.0.0`, `requests==2.34.2`, `cryptography`/transitive libs), but no external vulnerability scanner (`pip-audit`/`safety`) is installed in `.venv`.

---

## 2. Security Fixes Implemented

- **[`utils/security.py`](file:///e:/AI&DS%20Mini%20project/utils/security.py):** Added shared `validate_password_strength` (8–128 chars, letter + digit), `sanitize_and_save_image` (PIL `verify()` + pixel re-encoding stripping all EXIF/GPS metadata), and thread-safe `SlidingWindowRateLimiter` (`rate_limiter`).
- **[`config.py`](file:///e:/AI&DS%20Mini%20project/config.py) & [`app.py`](file:///e:/AI&DS%20Mini%20project/app.py):** Added `MAX_CONTENT_LENGTH` (16 MB), restricted `CORS_ORIGINS` (eliminating global `*` wildcard), added `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cache-Control: no-store, no-cache, must-revalidate, private` on sensitive farmer/admin/finance routes, non-development `SECRET_KEY` warning, and `413` / `429` error handlers.
- **[`routes/auth.py`](file:///e:/AI&DS%20Mini%20project/routes/auth.py), [`routes/admin.py`](file:///e:/AI&DS%20Mini%20project/routes/admin.py), [`routes/marketplace.py`](file:///e:/AI&DS%20Mini%20project/routes/marketplace.py):** Enforced `validate_password_strength` on registration/reset/password-change and sliding-window HTTP `429` throttling on `/login`, `/forgot-password`, `/reset-password`, `/admin/login`, and `/marketplace/buyer/login`.
- **[`routes/farmer.py`](file:///e:/AI&DS%20Mini%20project/routes/farmer.py) & [`routes/profit_calculator.py`](file:///e:/AI&DS%20Mini%20project/routes/profit_calculator.py):** Scoped `/api/history` and `/api/profit-calculator/history` strictly to `current_user.id` for farmers and `user_id IS NULL` demo records for guests, fixed IDOR on `delete_recommendation`, `view_report`, and `/api/profit-calculator/history/<id>` using strict `AdminUser`/`User` ownership checks, and redirected `BuyerAccount` on `/profile` cleanly.
- **[`routes/recommendation.py`](file:///e:/AI&DS%20Mini%20project/routes/recommendation.py), [`routes/farming_calendar.py`](file:///e:/AI&DS%20Mini%20project/routes/farming_calendar.py), [`routes/weather.py`](file:///e:/AI&DS%20Mini%20project/routes/weather.py), [`routes/assistant.py`](file:///e:/AI&DS%20Mini%20project/routes/assistant.py), [`routes/soil_health.py`](file:///e:/AI&DS%20Mini%20project/routes/soil_health.py), [`routes/pilot.py`](file:///e:/AI&DS%20Mini%20project/routes/pilot.py), [`routes/marketplace.py`](file:///e:/AI&DS%20Mini%20project/routes/marketplace.py), & [`routes/billing.py`](file:///e:/AI&DS%20Mini%20project/routes/billing.py):** Removed raw `str(e)` exception leakage across 500 JSON responses and error flashes, and added safe integer parsing on marketplace payment/delivery/review form IDs.
- **[`routes/disease.py`](file:///e:/AI&DS%20Mini%20project/routes/disease.py), [`routes/farm_management.py`](file:///e:/AI&DS%20Mini%20project/routes/farm_management.py), [`routes/agri_partnerships.py`](file:///e:/AI&DS%20Mini%20project/routes/agri_partnerships.py):** Replaced raw `.save()` image writes with `sanitize_and_save_image()`.
- **[`templates/pilot_program_detail.html`](file:///e:/AI&DS%20Mini%20project/templates/pilot_program_detail.html) & [`routes/billing.py`](file:///e:/AI&DS%20Mini%20project/routes/billing.py):** Removed unsafe `| safe` filter on `program.objectives` and removed raw exception text from invoice error flash messages.

---

## 3. Farmer Privacy Improvements

- **Explicit Registration Consent ([`routes/auth.py`](file:///e:/AI&DS%20Mini%20project/routes/auth.py), [`register.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/register.html)):** Removed pre-checked consent bypass in HTML form (`consent_form=1`), validated checkbox acceptance server-side, and persisted actual `terms_accepted` & `privacy_accepted` booleans.
- **Privacy Controls & Self-Service Account Deletion ([`routes/farmer.py`](file:///e:/AI&DS%20Mini%20project/routes/farmer.py), [`profile.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/profile.html)):** Added `update_privacy` toggle for `FarmerProfile.consent_for_ai_personalization` and password + `"DELETE"` keyword-confirmed self-service account deactivation & PII anonymization (`full_name`, `email`, `mobile_number`, `village`, `taluk`, session invalidation, and `ACCOUNT_DELETED` audit event).
- **EXIF GPS Stripping, Notification Preview Privacy & Marketplace Masking:** Verified field photos uploaded via disease detection and mobile APIs strip EXIF GPS tags; public `/api/marketplace/listings` masks location (`Undisclosed`) and omits `seller_phone`/`email` when `location_consent=False`; and [`services/notification_service.py`](file:///e:/AI&DS%20Mini%20project/services/notification_service.py) omits exact rupee offers/totals and delivery street addresses from marketplace notification preview descriptions.

---

## 4. Accessibility Improvements

- **Dynamic Screen-Reader Locale ([`base.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/base.html)):** Replaced hardcoded `<html lang="en">` with `<html lang="{{ bcp47 or current_lang or 'en' }}">` (verified emitting `lang="kn-IN"` for Kannada farmers).
- **Keyboard Skip Navigation, Homepage & Weather ARIA & Contrast Indicators ([`base.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/base.html), [`index.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/index.html), [`weather.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/weather.html), [`style.css`](file:///e:/AI&DS%20Mini%20project/frontend/static/css/style.css)):** Added `Skip to main content` link (`#main-content`), `tabindex="-1"` on `<main>`, high-contrast `:focus-visible` outlines, upgraded `.navbar-agro .text-white-50` & `.footer-agro .text-white-50` contrast (`rgba(255, 255, 255, 0.88)`), `min-height: 44px` mobile bottom-nav touch targets, explicit `<label for="...">` bindings in `index.html` (`#contactFeedbackForm`) and `profile.html` security/privacy forms, semantic `<h1` and `aria-label` controls in `weather.html`, `aria-label` on floating Voice Assistant button, and descriptive `alt` text on leaf thumbnails.

---

## 5. Performance Improvements

- **Non-Blocking JS (`defer`) ([`base.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/base.html)):** Added `defer` on `bootstrap.bundle.min.js`, `main.js`, `offline-storage.js`, `farming-notes.js`, `sync-service.js`, and `pwa-app.js` to unblock first render on slower mobile connections.
- **Static Browser Caching ([`app.py`](file:///e:/AI&DS%20Mini%20project/app.py)):** Configured `Cache-Control: public, max-age=604800` for `/static/css/`, `/static/js/`, `/static/brand/`, `/static/icons/`, and `/static/images/` while keeping `/static/uploads/` and private dynamic routes uncached (`no-store`).
- **Lazy Image Loading & Marketplace Pagination ([`marketplace_home.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/marketplace_home.html), [`disease_detection.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/disease_detection.html), [`marketplace_service.py`](file:///e:/AI&DS%20Mini%20project/services/marketplace_service.py)):** Added `loading="lazy"` to listing cards and recent scan thumbnails, and added offset/limit pagination (`page`, `per_page`) to `search_listings`.

---

## 6. Mobile, Offline & Network Recovery Results

- **Service Worker Scope & Cache Privacy ([`sw.js`](file:///e:/AI&DS%20Mini%20project/frontend/static/sw.js)):** Expanded `NEVER_CACHE_PATTERNS` to exclude `/api/finance/`, `/api/yield/`, `/api/post-harvest/`, `/api/marketplace/`, `/api/pwa/`, `/api/satellite/`, `/api/history`, `/dashboard`, `/reports`, `/finance/`, `/yield-prediction`, and `/post-harvest` from CacheStorage.
- **Stale Cached Data Disclosure, Double-Submit Guard & DB Outage Recovery ([`sw.js`](file:///e:/AI&DS%20Mini%20project/frontend/static/sw.js), [`offline.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/offline.html), [`base.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/base.html), [`app.py`](file:///e:/AI&DS%20Mini%20project/app.py)):** Tagged cached offline responses with `X-SmartFarm-Cached: stale-offline`, added live `#sfOfflineBanner` offline indicator and duplicate POST form-submit prevention in `base.html`, added an explicit cached-data staleness warning on `/offline`, and updated `/api/health` to return HTTP `503` (`degraded` / `unavailable`) without exposing driver error text if database connectivity fails.
- *Scope Note:* Mobile viewport layout, offline caching rules, and responsive endpoints were verified via automated Flask/HTML/SW assertions (`test_security_privacy_audit.py`, `test_pwa.py`, `test_mobile_android.py`); visual inspection on physical 2G/3G mobile browsers was not run in this environment.

---

## 7. Remaining Vulnerabilities & Limitations

1. **Process-Local Rate Limiter:** In-memory rate limiting resets on server restart and does not share counters across multiple WSGI worker processes (Redis backing recommended for production).
2. **Legacy Inline Scripts / Strict CSP:** A strict `Content-Security-Policy` disabling `'unsafe-inline'` was not added without refactoring inline `<script>` tags across page templates.
3. **Unverified External CVE Feed & Legacy `Query.get()` Warnings:** No `pip-audit` scanner was available in `.venv` to query live CVE databases against installed dependencies.
4. **Live Weather API Offline Fallback:** External weather/Mandi data relies on network connectivity; offline mode surfaces clear staleness notices instead of fabricated forecasts.

---

## 8. Actual Test Results

Executed after latest final edits using `.venv\Scripts\python.exe -m pytest`:

```
tests/test_security_privacy_audit.py
tests/test_farming_calendar.py
tests/test_marketplace_upgrade.py
tests/test_weather.py
tests/test_soil_health.py
tests/test_pilot_module.py
tests/test_advanced_recommendation_ui.py
tests/test_pwa.py
tests/test_app.py
```

- **Latest Run Result:** **`123 passed`**, `0` failed, `0` skipped (`49` legacy SQLAlchemy `Query.get()` warnings in pre-existing pilot/helper calls) in `156.85s` (exit code `0`).
- **Earlier Regression Runs (prior passes):** `106 passed` (12 suites, including `test_system_integration_e2e.py`, `test_farmer_profile_system.py`, `test_dashboard_and_admin.py`, `test_post_harvest_upgrade.py`, `test_yield_forecast_upgrade.py`, `test_disease_system.py`, `test_mobile_android.py`) and `65 passed` (`0` failed).

---

## 9. Files Modified & Created

- [`utils/security.py`](file:///e:/AI&DS%20Mini%20project/utils/security.py)
- [`config.py`](file:///e:/AI&DS%20Mini%20project/config.py)
- [`app.py`](file:///e:/AI&DS%20Mini%20project/app.py)
- [`routes/auth.py`](file:///e:/AI&DS%20Mini%20project/routes/auth.py)
- [`routes/farmer.py`](file:///e:/AI&DS%20Mini%20project/routes/farmer.py)
- [`routes/disease.py`](file:///e:/AI&DS%20Mini%20project/routes/disease.py)
- [`routes/farm_management.py`](file:///e:/AI&DS%20Mini%20project/routes/farm_management.py)
- [`routes/agri_partnerships.py`](file:///e:/AI&DS%20Mini%20project/routes/agri_partnerships.py)
- [`routes/admin.py`](file:///e:/AI&DS%20Mini%20project/routes/admin.py)
- [`routes/marketplace.py`](file:///e:/AI&DS%20Mini%20project/routes/marketplace.py)
- [`routes/billing.py`](file:///e:/AI&DS%20Mini%20project/routes/billing.py)
- [`routes/profit_calculator.py`](file:///e:/AI&DS%20Mini%20project/routes/profit_calculator.py)
- [`routes/recommendation.py`](file:///e:/AI&DS%20Mini%20project/routes/recommendation.py)
- [`routes/farming_calendar.py`](file:///e:/AI&DS%20Mini%20project/routes/farming_calendar.py)
- [`routes/weather.py`](file:///e:/AI&DS%20Mini%20project/routes/weather.py)
- [`routes/assistant.py`](file:///e:/AI&DS%20Mini%20project/routes/assistant.py)
- [`routes/soil_health.py`](file:///e:/AI&DS%20Mini%20project/routes/soil_health.py)
- [`routes/pilot.py`](file:///e:/AI&DS%20Mini%20project/routes/pilot.py)
- [`services/notification_service.py`](file:///e:/AI&DS%20Mini%20project/services/notification_service.py)
- [`services/marketplace_service.py`](file:///e:/AI&DS%20Mini%20project/services/marketplace_service.py)
- [`frontend/templates/base.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/base.html)
- [`frontend/templates/index.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/index.html)
- [`frontend/templates/weather.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/weather.html)
- [`frontend/templates/register.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/register.html)
- [`frontend/templates/profile.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/profile.html)
- [`frontend/templates/offline.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/offline.html)
- [`frontend/templates/marketplace_home.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/marketplace_home.html)
- [`frontend/templates/disease_detection.html`](file:///e:/AI&DS%20Mini%20project/frontend/templates/disease_detection.html)
- [`templates/pilot_program_detail.html`](file:///e:/AI&DS%20Mini%20project/templates/pilot_program_detail.html)
- [`frontend/static/css/style.css`](file:///e:/AI&DS%20Mini%20project/frontend/static/css/style.css)
- [`frontend/static/sw.js`](file:///e:/AI&DS%20Mini%20project/frontend/static/sw.js)
- [`tests/test_security_privacy_audit.py`](file:///e:/AI&DS%20Mini%20project/tests/test_security_privacy_audit.py) *(new)*
- [`SECURITY_PRIVACY_AUDIT_REPORT.md`](file:///e:/AI&DS%20Mini%20project/SECURITY_PRIVACY_AUDIT_REPORT.md) *(new)*

---

## 10. Final Recommendations

1. Configure a strong random `SECRET_KEY`, explicit `CORS_ORIGINS`, and `FLASK_ENV=production` behind HTTPS (`SESSION_COOKIE_SECURE=True`) before any deployment.
2. Back `SlidingWindowRateLimiter` with Redis if running multiple Gunicorn/Waitress workers.
3. Run `pip-audit` in CI/CD before releases to monitor Flask, Pillow, SQLAlchemy, TensorFlow, and Requests advisories.
4. Perform manual screen-reader (TalkBack/NVDA) and throttled 3G testing on physical Android devices in Kannada, Marathi, Hindi, and English.
