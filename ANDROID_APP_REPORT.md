# SMART FARM AI — Android Mobile Application Architecture & Build Report

## 1. Architecture Selection (Phase 1)

| Approach | Assessment | Decision |
| :--- | :--- | :--- |
| **Capacitor (`@capacitor/android`)** + Responsive Flask/PWA UI | Reuses existing Flask backend, ML models, SQLite/SQLAlchemy DB, authentication sessions, 40+ templates, multilingual translation, and offline Service Worker while packaging a native Android APK/AAB with native permissions (`CAMERA`, `RECORD_AUDIO`, `POST_NOTIFICATIONS`) and splash screen. | **Selected** |
| Progressive Web App (PWA) only | Zero duplicate code, offline caching supported, but cannot generate a standalone `.apk`/`.aab` for Google Play Store distribution or declare Android native manifest permissions. | Retained as companion layer (`frontend/static/manifest.json`, `sw.js`) |
| React Native | Would require rebuilding 40+ Jinja/Bootstrap screens, form logic, and client APIs in React Native JSX and maintaining two separate UI codebases. | Rejected (high duplication/cost) |
| Flutter | Would require rewriting the entire frontend in Dart and duplicating all UI screens and validation flows. | Rejected (high duplication/cost) |

## 2. Implemented Backend & Web Mobile Layer (Phases 2–7)

### Routes (`routes/mobile_app.py` -> `mobile_bp`)
- **`GET /mobile`** (`mobile.mobile_home`): Mobile-first touch dashboard (`frontend/templates/mobile_home.html`) with large tap targets linking all core farmer modules:
  1. Home Dashboard (`/dashboard`)
  2. Farmer Profile (`/profile`)
  3. Crop Recommendation (`/recommendation`)
  4. Weather (`/weather`)
  5. Irrigation (`/irrigation`)
  6. Pest & Disease Detection (`/disease-detection`)
  7. Mandi Prices (`/market-intelligence`)
  8. Farming Calendar (`/farming-calendar`)
  9. AI Farming Assistant (`/ai-assistant`)
  10. Notifications (`/notifications`)
  11. Farmer Community (`/community`)
  12. Settings (`/mobile/settings`)
- **`GET /mobile/settings`** (`mobile.mobile_settings`): Multilingual selector (`kn`, `hi`, `mr`, `en`), notification preferences link (`notifications.notification_preferences_page`), password reset (`/forgot-password`), logout + client cache clear, and Capacitor Backend API Base URL configurator.
- **`GET /api/mobile/offline-bundle`** (`@_farmer_auth_required`): Exports only the authenticated farmer's `Farm`, `SavedRecommendation`, `CalendarActivity`, `IrrigationSchedule`, `FarmingNote`, and published `AgriResourceLibrary` guides with `cached_at` (UTC ISO-8601) and `stale_after_hours: 24`. Unauthenticated requests return HTTP `401`; non-farmer accounts (e.g., `AdminUser`) receive `403`.
- **`POST /api/mobile/sync`** (`@_farmer_auth_required`): Syncs queued offline notes (deduplicated per `user_id` + `local_id`) and calendar activity completions (`CalendarActivity.user_id == current_user.id` strictly enforced).
- **`POST /api/mobile/upload-photo`** (`@_farmer_auth_required`): Accepts camera/gallery uploads (`photo_type` in `crop | soil | pest | disease`), restricts extensions (`.jpg`, `.jpeg`, `.png`, `.webp`) and size (`<= 5 MB`), verifies image integrity with Pillow, strips EXIF/GPS metadata, and writes UUID filenames to `frontend/static/uploads/mobile/`.

### Client Sync, Service Worker & PWA Integration
- **`frontend/static/js/mobile-app-sync.js`**: Scopes cached offline snapshots per farmer (`smart_farm_offline_bundle_u_<id>`), computes `hours_old` and `is_outdated` (`>= 24` hours), queues offline mutations (`queueOfflineChange`), triggers `syncPendingChanges()` on `online`, clears user data on logout (`clearUserOfflineData`), and manages configurable Capacitor API base URLs.
- **`frontend/static/sw.js`**: Added `/api/mobile/`, `/api/irrigation/`, `/api/market-intel/`, and `/api/multi-agent/` to `NEVER_CACHE_PATTERNS` so dynamic private API responses are never served stale from Service Worker cache.
- **`frontend/static/manifest.json`**: Preserved `"start_url": "/"` and added `"Mobile App Dashboard"` shortcut targeting `/mobile`.

## 3. Native Android Capacitor Project (`mobile-android/`, Phase 8)

Generated with Capacitor CLI (`@capacitor/core`, `@capacitor/cli`, `@capacitor/android` `^6.1.2`):
- **`mobile-android/capacitor.config.json`**: `appId: "com.smartfarmai.app"`, `appName: "SMART FARM AI"`, `webDir: "www"`, `server.url: "http://10.0.2.2:5000/mobile"`, `SplashScreen` (`#198754`), and `PushNotifications`.
- **Installed Capacitor Plugins**:
  - `@capacitor/camera` (`6.1.3`)
  - `@capacitor/local-notifications` (`6.1.3`)
  - `@capacitor/network` (`6.0.4`)
  - `@capacitor/push-notifications` (`6.0.5`)
  - `@capacitor/splash-screen` (`6.0.4`)
- **Android Manifest & Security Config (`mobile-android/android/app/src/main/`)**:
  - `AndroidManifest.xml`: Declares `INTERNET`, `ACCESS_NETWORK_STATE`, `CAMERA`, `RECORD_AUDIO`, `READ_MEDIA_IMAGES`, `READ_EXTERNAL_STORAGE` (`maxSdkVersion="32"`), `POST_NOTIFICATIONS`, and `@xml/network_security_config`.
  - `res/xml/network_security_config.xml`: Enforces HTTPS (`cleartextTrafficPermitted="false"`) globally, permitting cleartext HTTP strictly for local emulator/dev hosts (`10.0.2.2`, `127.0.0.1`, `localhost`).
  - Launcher icons copied from `frontend/static/icons/` into `mipmap-{mdpi,hdpi,xhdpi,xxhdpi,xxxhdpi}/ic_launcher*.png`.

## 4. APK Build Status & Local Build Instructions

- **Current APK Status on This Machine:** **NOT COMPILED (no `.apk` generated).**
  - Node.js (`v25.8.1`), Capacitor dependencies (`mobile-android/node_modules/`), and native Gradle wrapper (`mobile-android/android/gradlew.bat`) are generated and ready.
  - **Blocker:** Android SDK (`ANDROID_HOME` / `ANDROID_SDK_ROOT` and `%LOCALAPPDATA%\Android\Sdk`) is **not installed** on this workstation (and default `java` on `PATH` is Java 8 while `C:\Program Files\Java\jdk-25` is available separately). Without Android SDK Platform Tools & Build Tools installed, `./gradlew assembleDebug` cannot compile an APK.

### How to Build the Debug APK or Play Store AAB on a Machine with Android Studio / SDK
```powershell
# 1. Start the Flask backend on port 5000 (reachable by emulator at 10.0.2.2:5000)
python app.py

# 2. Ensure JAVA_HOME points to JDK 17+ and ANDROID_HOME points to Android SDK
#    (Update server.url in mobile-android/capacitor.config.json to your HTTPS domain before release)
cd mobile-android
node ".\node_modules\@capacitor\cli\bin\capacitor" sync android

# 3. Build Debug APK or Release AAB
cd android
.\gradlew.bat assembleDebug
# Output APK: mobile-android\android\app\build\outputs\apk\debug\app-debug.apk

# Or Play Store App Bundle (configure keystore in android/app/build.gradle):
.\gradlew.bat bundleRelease

# 4. Install on connected USB device or Android Emulator:
adb install app\build\outputs\apk\debug\app-debug.apk
```

## 5. Verification Results (Phase 9)

Executed after final template and test edits:
```text
pytest tests/test_mobile_android.py tests/test_pwa.py -v
27 passed in 120.44s (0 failed, 0 skipped)
```
- `tests/test_mobile_android.py` (7/7 passed): Mobile Home & Settings routes (`/mobile`, `/mobile/settings`), auth/assistant/notification endpoints, unauthenticated & Admin rejection on `/api/mobile/offline-bundle`, strict cross-farmer isolation on `/api/mobile/offline-bundle` & `/api/mobile/sync`, `local_id` note deduplication, camera EXIF/GPS metadata stripping & extension validation on `/api/mobile/upload-photo`, and Capacitor Android config/manifest/security assertions.
- `tests/test_pwa.py` (20/20 passed): Confirms zero regressions to `/manifest.json`, `/sw.js`, Service Worker cache exclusions, offline notes, push notifications, and security headers.
