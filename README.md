# SMART FARM AI
### AI-Based Smart Crop Recommendation and Farmer Assistance System

*Empowering Farmers with Artificial Intelligence* — A full-stack Python Flask, SQLAlchemy, Machine Learning, PWA, and Capacitor Android decision-support platform designed for Indian farmers in **English, Kannada (ಕನ್ನಡ), Marathi (मराठी), and Hindi (हिन्दी)**.

---

## 1. Repository Structure (Preserved Modular Layout)

```text
SMART_FARM_AI/
├── app.py                     # Flask application factory, health check, error handlers & demo mode
├── config.py                  # Multi-environment configs (Development, Testing, Production)
├── extensions.py              # SQLAlchemy, Flask-Login, Bcrypt, and CORS extensions
├── routes/                    # 27 active Flask blueprints (+ agri_partnerships.py)
├── services/                  # 44 domain services (ML, Weather, Fertilizer, Irrigation, PDF, etc.)
├── database/                  # SQLAlchemy ORM models (88 relational tables in models.py)
├── models/                    # Serialized crop_model.pkl, disease_model.keras & evaluation metadata
├── training/                  # ML & CNN training, preprocessing & evaluation scripts
├── dataset/                   # Kaggle crop CSV (2,200 samples) & PlantVillage leaf subsets
├── utils/                     # Input boundary validators & CSRF/token/redirect security helpers
├── frontend/                  # Primary Jinja2 templates & static assets (CSS tokens, JS, SVGs, PWA)
├── assets/brand/              # Original SVG brand logos, icons, splash screen & tokens.css
├── mobile-android/            # Capacitor 6 Android wrapper project (com.smartfarmai.app)
├── backend/ & ai_engine/      # Step 2 baseline modular compatibility packages
├── documentation/             # College project reports (SRS, Design, DB, Testing, Manual, PDF)
├── demo/                      # Safe Demo Mode assets, sample CSV, screenshots & 56 Viva Q&As
├── release/                   # Final release audit, security, performance & deployment guides
├── submission/                # Packaged college submission deliverables (PDF, slides, diagrams, ZIP)
├── tests/                     # 37 pytest files (515 collected tests)
├── requirements.txt           # Pinned Python dependencies
└── .env.example               # Safe environment configuration template (no real secrets)
```

---

## 2. Installation & Project Setup

### Prerequisites
- Python **3.10+** (verified on Python `3.14.5`)
- Optional for native APK build: Node.js + **JDK 17+** + **Android SDK** (`ANDROID_HOME`)

### Setup Steps
```powershell
# 1. Open project directory & create virtual environment
cd "e:\AI&DS Mini project"
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Configure local environment variables (do not commit .env)
Copy-Item .env.example .env
# Generate a local SECRET_KEY:
python -c "import secrets; print(secrets.token_hex(32))"
```

### Dependencies (`requirements.txt`)
- **Web & Auth:** `Flask>=3.0.0`, `Flask-SQLAlchemy>=3.1.0`, `Flask-Login>=0.6.3`, `Flask-Bcrypt>=1.0.1`, `Flask-CORS>=4.0.0`, `python-dotenv`
- **AI / Data Science:** `scikit-learn>=1.3.0`, `pandas>=2.0.0`, `numpy>=1.24.0`, `joblib`, `matplotlib`, `seaborn`, plus `tensorflow`/`keras` & `Pillow`
- **PDF & Testing:** `reportlab>=4.0.0`, `requests>=2.31.0`, `pytest>=8.0.0`

---

## 3. Database & Machine Learning Model Setup

### Database Initialization
- Tables (`88` SQLAlchemy models in `database/models.py`) and agricultural reference catalogs (`22` crops, `21` schemes, `43` mandi records, `33` Karnataka district rows, `61` knowledge graph entities, `3` subscription tiers) are automatically created & seeded on first startup via `create_app()` inside `instance/crop_recommendation.db` (or the URI configured in `DATABASE_URL`).

### Machine Learning Artifacts
Pre-trained models and evaluation metadata ship in `models/`:
- `models/crop_model.pkl` (`RandomForestClassifier`, 22 crops, 7 features)
- `models/disease_model.keras` (`MobileNetV2`, 15 leaf classes)

To retrain from scratch:
```powershell
.\.venv\Scripts\python.exe training\train_model.py
.\.venv\Scripts\python.exe training\train_disease_model.py
```

---

## 4. Execution Commands & Testing

```powershell
# Start local development server (http://127.0.0.1:5000/)
.\.venv\Scripts\python.exe app.py

# Check health endpoint
curl http://127.0.0.1:5000/api/health

# Run core verification tests
.\.venv\Scripts\python.exe -m pytest tests/test_app.py tests/test_launch_and_onboarding.py tests/test_mobile_android.py tests/test_pwa.py -v
```

---

## 5. Key Web & REST API Endpoints

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/` & `/demo` | `GET` / `POST` | Branded landing page & Safe Demo Mode (`Karnataka`, `Maharashtra`, `Tamil Nadu`, `MP`) |
| `/register`, `/login`, `/logout` | `GET` / `POST` | Farmer account lifecycle (`Flask-Login` + `Bcrypt`) |
| `/recommendation`, `/crop-comparison` | `GET` / `POST` | 11-parameter crop prediction & multi-crop suitability comparison |
| `/weather`, `/fertilizers`, `/disease-detection` | `GET` / `POST` | Open-Meteo forecasts, NPK nutrition & 15-class CNN leaf screening |
| `/profit-calculator`, `/farming-calendar`, `/reports` | `GET` / `POST` | Cultivation profit estimator, lifecycle task schedules & ReportLab PDF/CSV exports |
| `/chatbot`, `/assistant`, `/mobile` | `GET` / `POST` | Multilingual AI voice/chat assistant (`EN/KN/MR/HI`) & mobile PWA hub |
| `/api/health` | `GET` | Database & application health telemetry JSON |
| `/api/crop-recommendation` | `POST` | Strict 11-parameter JSON crop prediction API |
| `/api/crop-comparison` | `POST` | Multi-crop comparison & 6-vector risk JSON API |
| `/api/weather/forecast` | `GET` | 7-day forecast & agro alert JSON API (`?location=Belagavi`) |
| `/api/mobile/offline-bundle`, `/api/mobile/sync` | `GET` / `POST` | Farmer-authenticated offline snapshot & `local_id` deduplicated resync |
| `/api/mobile/upload-photo` | `POST` | EXIF-stripped camera/gallery photo upload (`crop`, `soil`, `pest`, `disease`) |
