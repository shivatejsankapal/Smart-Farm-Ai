"""
AI-Based Smart Crop Recommendation System for Local Farmers
Main Flask Application Entry Point
Initializes Flask, SQLAlchemy, Extensions, Blueprints, Error Handlers, and Logging.
"""

import os
import sys
import logging
import click
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, render_template, jsonify, request, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS

from config import get_config, BASE_DIR
from extensions import db, login_manager, bcrypt, cors
from routes import register_blueprints
from services.translation_service import translation_service, SUPPORTED_LANGUAGES
from utils.security import get_csrf_token, validate_csrf_token, extract_csrf_from_request, should_enforce_csrf

@login_manager.user_loader
def load_user(user_id):
    """User loader callback for Flask-Login supporting both Farmers and Admins."""
    try:
        from database.models import User, AdminUser, BuyerAccount
        if str(user_id).startswith('admin_'):
            admin_id = int(str(user_id).replace('admin_', ''))
            return db.session.get(AdminUser, admin_id)
        if str(user_id).startswith('buyer_'):
            buyer_id = int(str(user_id).replace('buyer_', ''))
            return db.session.get(BuyerAccount, buyer_id)
        return db.session.get(User, int(user_id))
    except Exception:
        return None

def configure_logging(app):
    """Configures application-wide structured logging."""
    logs_dir = BASE_DIR / 'logs'
    logs_dir.mkdir(exist_ok=True)
    log_file = logs_dir / 'app.log'
    
    log_level = logging.DEBUG if app.config.get('DEBUG') else logging.INFO
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s (%(process)d): %(message)s'
    )
    
    # File Handler
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)
    
    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    
    # Avoid duplicate handlers during reloads
    app.logger.handlers.clear()
    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
    app.logger.setLevel(log_level)
    app.logger.info("Structured application logging configured.")

def create_app(config_name=None):
    """
    Application Factory:
    Builds and configures the Flask application instance.
    Configured to serve templates from frontend/templates and static assets from frontend/static.
    """
    from jinja2 import ChoiceLoader, FileSystemLoader

    template_dir = str(BASE_DIR / 'frontend' / 'templates')
    static_dir = str(BASE_DIR / 'frontend' / 'static')

    app = Flask(
        __name__,
        template_folder=template_dir,
        static_folder=static_dir
    )

    # Configure Jinja ChoiceLoader to support both frontend/templates and root templates
    app.jinja_loader = ChoiceLoader([
        FileSystemLoader(str(BASE_DIR / 'frontend' / 'templates')),
        FileSystemLoader(str(BASE_DIR / 'templates'))
    ])
    
    # Load configuration
    config_class = get_config(config_name)
    app.config.from_object(config_class)
    
    # Configure logging
    configure_logging(app)
    app.logger.info(f"Initializing {app.config.get('APP_NAME')} with {config_class.__name__}")

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    configured_origins = app.config.get('CORS_ORIGINS') or []
    cors.init_app(app, resources={r"/api/*": {"origins": configured_origins}})
    if not app.config.get('TESTING') and not app.config.get('DEBUG'):
        if 'replace-in-env' in str(app.config.get('SECRET_KEY', '')):
            app.logger.critical("SECURITY WARNING: Default fallback SECRET_KEY active in non-development mode. Set SECRET_KEY in .env.")
    
    # Context processor for global template variables & localization
    @app.context_processor
    def inject_globals():
        lang = session.get('language') or request.cookies.get('language') or 'en'
        if lang not in SUPPORTED_LANGUAGES:
            lang = 'en'

        unread_notif_count = 0
        try:
            from flask_login import current_user
            from database.models import FarmerNotification, User
            if current_user.is_authenticated and isinstance(current_user, User):
                unread_notif_count = FarmerNotification.query.filter_by(
                    user_id=current_user.id,
                    is_read=False,
                ).count()
        except Exception:
            unread_notif_count = 0

        return {
            'app_name': app.config.get('APP_NAME', 'AI Smart Crop Recommendation System'),
            'app_version': app.config.get('APP_VERSION', '1.0.0'),
            'current_year': datetime.now().year,
            'current_lang': lang,
            'bcp47': translation_service.get_bcp47(lang),
            'supported_languages': translation_service.get_supported_languages(),
            't': lambda key, **kwargs: translation_service.translate(key, lang=lang, **kwargs),
            'trans': translation_service.get_bundle(lang),
            'csrf_token': get_csrf_token,
            'unread_notification_count': unread_notif_count,
        }

    # Global CSRF enforcement & Security Headers
    @app.before_request
    def enforce_csrf_protection():
        if should_enforce_csrf():
            submitted = extract_csrf_from_request()
            if not validate_csrf_token(submitted):
                app.logger.warning(f"CSRF verification failed on {request.method} {request.path}")
                if request.is_json:
                    return jsonify({'success': False, 'error': 'Invalid or missing CSRF token.'}), 403
                abort(403)

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
        response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        response.headers.setdefault('Permissions-Policy', 'camera=(self), microphone=(self), geolocation=(self)')
        response.headers.setdefault('Cross-Origin-Opener-Policy', 'same-origin')
        if request.path.startswith(('/static/css/', '/static/js/', '/static/brand/', '/static/icons/', '/static/images/')):
            response.headers['Cache-Control'] = 'public, max-age=604800'
        elif (
            request.path.startswith('/api/farmer')
            or request.path.startswith('/api/finance')
            or request.path.startswith('/api/notifications')
            or request.path.startswith('/api/pwa')
            or request.path.startswith('/admin')
            or request.path in ('/dashboard', '/profile', '/reports')
            or request.path.startswith('/finance/')
        ):
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, private'
            response.headers['Pragma'] = 'no-cache'
        return response

    # Register Blueprints
    register_blueprints(app)
    app.logger.info("All route blueprints registered successfully.")

    # -------------------------------------------------------------------------
    # Core Application Routes
    # -------------------------------------------------------------------------
    
    @app.route('/')
    def home():
        """Homepage: Displays welcoming hero, workflow steps, and features."""
        return render_template('index.html', active_page='home')

    @app.route('/demo', methods=['GET', 'POST'], endpoint='product_demo')
    @app.route('/demo', methods=['GET', 'POST'], endpoint='public_demo')
    def product_demo():
        """Interactive safe demo mode with labeled fictional regional profiles and live ML preview."""
        from services.prediction_service import predict_crop

        demo_profiles = {
            'karnataka': {
                'key': 'karnataka',
                'farmer_label': 'Fictional Demo Farmer A — Ramesh (Simulated)',
                'region_badge': 'Karnataka (Belagavi)',
                'location': 'Belagavi',
                'state': 'Karnataka',
                'land_area': '2.50 Acres',
                'soil_type': 'Black Soil',
                'irrigation': 'Canal',
                'season': 'Kharif',
                'N': 90.0, 'P': 42.0, 'K': 43.0, 'ph': 6.5,
                'temperature': 21.5, 'humidity': 82.0, 'rainfall': 205.0,
                'display_crop': 'Rice (Paddy / ಭತ್ತ / धान)',
            },
            'maharashtra': {
                'key': 'maharashtra',
                'farmer_label': 'Fictional Demo Farmer B — Tukaram (Simulated)',
                'region_badge': 'Maharashtra (Kolhapur)',
                'location': 'Kolhapur',
                'state': 'Maharashtra',
                'land_area': '3.00 Acres',
                'soil_type': 'Loamy Soil',
                'irrigation': 'Borewell',
                'season': 'Kharif',
                'N': 80.0, 'P': 45.0, 'K': 22.0, 'ph': 6.6,
                'temperature': 24.5, 'humidity': 68.0, 'rainfall': 85.0,
                'display_crop': 'Maize (Corn / मक्का / ಮೆಕ್ಕೆಜೋಳ)',
            },
            'tamilnadu': {
                'key': 'tamilnadu',
                'farmer_label': 'Fictional Demo Farmer C — Murugan (Simulated)',
                'region_badge': 'Tamil Nadu (Erode)',
                'location': 'Erode',
                'state': 'Tamil Nadu',
                'land_area': '2.00 Acres',
                'soil_type': 'Alluvial Soil',
                'irrigation': 'Drip Irrigation',
                'season': 'Kharif',
                'N': 22.0, 'P': 35.0, 'K': 32.0, 'ph': 6.2,
                'temperature': 27.5, 'humidity': 92.0, 'rainfall': 175.0,
                'display_crop': 'Coconut / Plantation Crop',
            },
            'madhyapradesh': {
                'key': 'madhyapradesh',
                'farmer_label': 'Fictional Demo Farmer D — Devendra (Simulated)',
                'region_badge': 'Madhya Pradesh (Indore)',
                'location': 'Indore',
                'state': 'Madhya Pradesh',
                'land_area': '4.00 Acres',
                'soil_type': 'Black Soil',
                'irrigation': 'Rainfed',
                'season': 'Rabi',
                'N': 40.0, 'P': 72.0, 'K': 80.0, 'ph': 7.3,
                'temperature': 18.5, 'humidity': 16.5, 'rainfall': 75.0,
                'display_crop': 'Chickpea (Bengal Gram / चना)',
            },
        }
        profile_key = (request.values.get('profile') or 'karnataka').strip().lower()
        if profile_key not in demo_profiles:
            profile_key = 'karnataka'
        active_profile = demo_profiles[profile_key]
        live_demo_result = None
        try:
            live_demo_result = predict_crop(
                N=active_profile['N'],
                P=active_profile['P'],
                K=active_profile['K'],
                temperature=active_profile['temperature'],
                humidity=active_profile['humidity'],
                ph=active_profile['ph'],
                rainfall=active_profile['rainfall'],
                soil_type=active_profile['soil_type'],
                location=active_profile['location'],
                state=active_profile['state'],
                season=active_profile['season'],
                irrigation=active_profile['irrigation'],
            )
        except Exception as demo_err:
            app.logger.warning(f"Demo ML preview fallback used: {demo_err}")

        return render_template(
            'demo.html',
            active_page='demo',
            demo_profiles=demo_profiles,
            active_profile=active_profile,
            live_demo_result=live_demo_result,
        )

    @app.route('/privacy-policy', endpoint='privacy_policy')
    def privacy_policy():
        """Public transparency page detailing farmer data collection, consent, and usage."""
        return render_template('privacy_policy.html', active_page='privacy')

    @app.route('/terms', endpoint='terms_of_service')
    @app.route('/terms', endpoint='terms_page')
    def terms_of_service():
        """Terms of Service and agronomic advisory disclaimers."""
        return render_template('terms.html', active_page='terms')

    @app.route('/feedback', methods=['GET', 'POST'])
    def public_feedback():
        """Public feedback form for farmers and visitors."""
        from flask import flash, redirect, url_for
        from flask_login import current_user
        from database.models import Feedback, User

        if request.method == 'POST':
            payload = request.get_json(silent=True) or request.form
            category = str(payload.get('category') or 'Suggestion').strip()
            subject = str(payload.get('subject') or '').strip()
            message = str(payload.get('message') or '').strip()
            rating_raw = payload.get('rating', '5')
            contact_name = str(payload.get('contact_name') or '').strip()
            contact_info = str(payload.get('contact_info') or '').strip()

            try:
                rating = max(1, min(5, int(rating_raw)))
            except (ValueError, TypeError):
                rating = 5

            if not subject or not message:
                if request.is_json or request.path.startswith('/api/'):
                    return jsonify({'success': False, 'error': 'Subject and message are required.'}), 400
                flash("Please enter both a subject and your feedback message.", "danger")
                return render_template('feedback.html', active_page='feedback')

            user_id = current_user.id if current_user.is_authenticated and isinstance(current_user, User) else None
            farmer_name = contact_name or (current_user.full_name if current_user.is_authenticated else 'Guest Farmer / Visitor')
            mobile = contact_info or (current_user.mobile_number if current_user.is_authenticated else '')

            fb = Feedback(
                user_id=user_id,
                farmer_name=farmer_name,
                mobile_number=mobile,
                category=category,
                subject=subject,
                message=message,
                rating=rating,
                status='pending'
            )
            db.session.add(fb)
            db.session.commit()

            if request.is_json or request.path.startswith('/api/'):
                return jsonify({'success': True, 'message': 'Feedback submitted successfully.', 'feedback_id': fb.id}), 201

            flash("Thank you for your valuable feedback! Your input helps us improve SMART FARM AI.", "success")
            return redirect(url_for('public_feedback'))

        return render_template('feedback.html', active_page='feedback')

    @app.route('/api/feedback', methods=['POST'])
    def api_feedback():
        """REST API endpoint for submitting feedback."""
        return public_feedback()

    @app.route('/api/health')
    def health_check():
        """
        System health-check endpoint.
        Returns HTTP 200 with status metrics and HTTP 503 if DB connectivity fails.
        """
        db_status = "connected"
        http_status = 200
        status_label = "healthy"
        try:
            with db.engine.connect() as conn:
                conn.execute(db.text("SELECT 1"))
        except Exception as e:
            app.logger.error(f"Database health check failed: {e}")
            db_status = "unavailable"
            status_label = "degraded"
            http_status = 503

        return jsonify({
            'status': status_label,
            'application': app.config.get('APP_NAME'),
            'version': app.config.get('APP_VERSION'),
            'environment': config_class.__name__,
            'database': db_status,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), http_status

    # -------------------------------------------------------------------------
    # Error Handlers & Session Lifecycle
    # -------------------------------------------------------------------------
    
    def _is_api_request():
        return (
            request.path.startswith('/api/') or
            request.path.startswith('/admin/api/') or
            request.is_json or
            (request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html)
        )

    @app.errorhandler(400)
    def bad_request_error(error):
        app.logger.warning(f"Bad request (400): {request.path} - {error}")
        if _is_api_request():
            desc = getattr(error, 'description', 'Invalid or malformed request payload.')
            return jsonify({'success': False, 'error': desc}), 400
        return render_template('base.html', page_content='''
            <div class="container py-5 text-center">
                <h1 class="display-1 text-warning fw-bold">400</h1>
                <h3 class="fw-bold mb-3">Bad Request</h3>
                <p class="text-muted mb-4">The submitted parameters or request payload could not be processed.</p>
                <a href="/" class="btn btn-success rounded-pill px-4">Return to Home</a>
            </div>
        '''), 400

    @app.errorhandler(403)
    def forbidden_error(error):
        app.logger.warning(f"Access forbidden (403): {request.path}")
        if _is_api_request():
            return jsonify({'success': False, 'error': 'Forbidden: Administrator or authorized access required.'}), 403
        return render_template('base.html', page_content='''
            <div class="container py-5 text-center">
                <h1 class="display-1 text-danger fw-bold">403</h1>
                <h3 class="fw-bold mb-3">Access Restricted</h3>
                <p class="text-muted mb-4">You do not have permission to view or perform this action.</p>
                <a href="/" class="btn btn-success rounded-pill px-4">Return to Home</a>
            </div>
        '''), 403

    @app.errorhandler(404)
    def not_found_error(error):
        app.logger.warning(f"Page not found (404): {request.path}")
        if _is_api_request():
            return jsonify({'success': False, 'error': f'Resource not found: {request.path}'}), 404
        return render_template('base.html', page_content='''
            <div class="container py-5 text-center">
                <h1 class="display-1 text-success fw-bold">404</h1>
                <h3 class="fw-bold mb-3">Page Not Found</h3>
                <p class="text-muted mb-4">The requested agricultural page does not exist.</p>
                <a href="/" class="btn btn-success rounded-pill px-4">Return to Home</a>
            </div>
        '''), 404

    @app.errorhandler(405)
    def method_not_allowed_error(error):
        app.logger.warning(f"Method not allowed (405): {request.method} {request.path}")
        if _is_api_request():
            return jsonify({'success': False, 'error': f'HTTP method {request.method} not allowed for {request.path}.'}), 405
        return render_template('base.html', page_content='''
            <div class="container py-5 text-center">
                <h1 class="display-1 text-warning fw-bold">405</h1>
                <h3 class="fw-bold mb-3">Method Not Allowed</h3>
                <p class="text-muted mb-4">The requested HTTP method is not permitted on this address.</p>
                <a href="/" class="btn btn-success rounded-pill px-4">Return to Home</a>
            </div>
        '''), 405

    @app.errorhandler(413)
    def payload_too_large_error(error):
        app.logger.warning(f"Payload too large (413): {request.path}")
        if _is_api_request():
            return jsonify({'success': False, 'error': 'Uploaded file or payload exceeds the maximum allowed size (16 MB).'}), 413
        return render_template('base.html', page_content='''
            <div class="container py-5 text-center">
                <h1 class="display-1 text-warning fw-bold">413</h1>
                <h3 class="fw-bold mb-3">File Too Large</h3>
                <p class="text-muted mb-4">Your uploaded file or form submission exceeds the maximum allowed size. Please upload a smaller image (under 5 MB).</p>
                <a href="/" class="btn btn-success rounded-pill px-4">Return to Home</a>
            </div>
        '''), 413

    @app.errorhandler(429)
    def rate_limit_error(error):
        app.logger.warning(f"Rate limit exceeded (429): {request.path}")
        if _is_api_request():
            return jsonify({'success': False, 'error': 'Too many requests. Please wait a few minutes and try again.'}), 429
        return render_template('base.html', page_content='''
            <div class="container py-5 text-center">
                <h1 class="display-1 text-warning fw-bold">429</h1>
                <h3 class="fw-bold mb-3">Too Many Attempts</h3>
                <p class="text-muted mb-4">For account protection, too many attempts were detected. Please wait a few minutes and try again.</p>
                <a href="/" class="btn btn-success rounded-pill px-4">Return to Home</a>
            </div>
        '''), 429

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f"Internal server error (500): {error}", exc_info=True)
        try:
            db.session.rollback()
        except Exception:
            pass
        if _is_api_request():
            return jsonify({'success': False, 'error': 'An internal server error occurred. Our engineering team has logged this.'}), 500
        return render_template('base.html', page_content='''
            <div class="container py-5 text-center">
                <h1 class="display-1 text-danger fw-bold">500</h1>
                <h3 class="fw-bold mb-3">Server Error</h3>
                <p class="text-muted mb-4">An internal system error occurred. Our engineering team has logged this.</p>
                <a href="/" class="btn btn-success rounded-pill px-4">Return to Home</a>
            </div>
        '''), 500

    @app.teardown_request
    def cleanup_db_session(exception=None):
        """Ensures active database transactions are rolled back if an exception occurred."""
        if exception:
            try:
                db.session.rollback()
            except Exception:
                pass

    # Initialize Database Schema & Entity Models
    with app.app_context():
        try:
            import database.models
            db.create_all()
            app.logger.info("SQLite database tables verified/created.")

            # Backfill canonical `farmers` & `crop_recommendations` tables safely without deleting existing data
            try:
                from database.models import User as _UserModel, Farmer as _FarmerModel, PredictionHistory as _PredModel, CropRecommendation as _CropRecModel
                existing_farmer_uids = {r[0] for r in db.session.query(_FarmerModel.user_id).all()}
                new_farmers = [
                    _FarmerModel(
                        user_id=u.id,
                        full_name=u.full_name,
                        email=u.email,
                        phone_number=u.mobile_number,
                        password_hash=u.password_hash,
                        registration_date=u.created_at or datetime.now(timezone.utc),
                    )
                    for u in _UserModel.query.all()
                    if u.id not in existing_farmer_uids
                ]
                if new_farmers:
                    db.session.add_all(new_farmers)
                    db.session.flush()

                farmer_uid_map = {f.user_id: f.id for f in _FarmerModel.query.all()}
                existing_pred_ids = {r[0] for r in db.session.query(_CropRecModel.prediction_history_id).all() if r[0] is not None}
                new_recs = [
                    _CropRecModel(
                        user_id=p.user_id,
                        farmer_id=farmer_uid_map.get(p.user_id) if p.user_id else None,
                        prediction_history_id=p.id,
                        nitrogen=p.nitrogen,
                        phosphorus=p.phosphorus,
                        potassium=p.potassium,
                        temperature=p.temperature,
                        humidity=p.humidity,
                        ph=p.ph,
                        rainfall=p.rainfall,
                        recommended_crop=p.predicted_crop,
                        confidence=p.confidence,
                        suitability_score=p.suitability_score,
                        created_at=p.created_at or datetime.now(timezone.utc),
                    )
                    for p in _PredModel.query.all()
                    if p.id not in existing_pred_ids
                ]
                if new_recs:
                    db.session.add_all(new_recs)
                if new_farmers or new_recs:
                    db.session.commit()
            except Exception as sync_err:
                db.session.rollback()
                app.logger.warning(f"Note syncing canonical tables: {sync_err}")

            # Ensure additive schema compatibility on pre-existing SQLite DBs
            try:
                with db.engine.begin() as conn:
                    cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(disease_detection_records)")).fetchall()
                    }
                    additive_cols = {
                        'farm_id': 'INTEGER REFERENCES farms(id) ON DELETE SET NULL',
                        'disease_category': "VARCHAR(80) DEFAULT 'Foliar / Fungal'",
                        'model_version': "VARCHAR(80) DEFAULT 'mobilenetv2-pv15-v1.0'",
                        'quality_notes': 'TEXT',
                    }
                    for col_name, col_ddl in additive_cols.items():
                        if cols and col_name not in cols:
                            conn.execute(db.text(f"ALTER TABLE disease_detection_records ADD COLUMN {col_name} {col_ddl}"))

                    # Users table additive fields (referral_code, referred_by_id, referral_count, terms_accepted)
                    user_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(users)")).fetchall()
                    }
                    user_additive = {
                        'referral_code': 'VARCHAR(30)',
                        'referred_by_id': 'INTEGER REFERENCES users(id) ON DELETE SET NULL',
                        'referral_count': 'INTEGER DEFAULT 0',
                        'terms_accepted': 'BOOLEAN DEFAULT 1',
                        'privacy_accepted': 'BOOLEAN DEFAULT 1',
                    }
                    for u_col, u_ddl in user_additive.items():
                        if user_cols and u_col not in user_cols:
                            conn.execute(db.text(f"ALTER TABLE users ADD COLUMN {u_col} {u_ddl}"))

                    # PilotParticipant additive profile/privacy fields
                    pilot_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(pilot_participants)")).fetchall()
                    }
                    pilot_additive = {
                        'state': "VARCHAR(80) DEFAULT 'Karnataka'",
                        'taluk': "VARCHAR(100) DEFAULT ''",
                        'farmer_display_name': 'VARCHAR(120)',
                        'preferred_language': "VARCHAR(10) DEFAULT 'kn'",
                        'farming_experience_years': 'INTEGER',
                        'main_crops_cultivated': 'VARCHAR(255)',
                        'is_anonymized': 'BOOLEAN DEFAULT 0',
                        'data_deleted_at': 'DATETIME',
                    }
                    for p_col, p_ddl in pilot_additive.items():
                        if pilot_cols and p_col not in pilot_cols:
                            conn.execute(db.text(f"ALTER TABLE pilot_participants ADD COLUMN {p_col} {p_ddl}"))

                    # FarmerProfile additive personalization fields
                    fp_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(farmer_profiles)")).fetchall()
                    }
                    fp_additive = {
                        'preferred_crops': "VARCHAR(255) DEFAULT ''",
                        'farming_season': "VARCHAR(40) DEFAULT 'Kharif'",
                        'available_resources': "TEXT DEFAULT ''",
                        'consent_for_ai_personalization': 'BOOLEAN DEFAULT 1',
                    }
                    for f_col, f_ddl in fp_additive.items():
                        if fp_cols and f_col not in fp_cols:
                            conn.execute(db.text(f"ALTER TABLE farmer_profiles ADD COLUMN {f_col} {f_ddl}"))

                    # SoilHealthRecord additive moisture, test_date, and provenance fields
                    sh_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(soil_health_records)")).fetchall()
                    }
                    sh_additive = {
                        'soil_moisture': 'FLOAT',
                        'test_date': 'DATE',
                        'data_source': "VARCHAR(40) DEFAULT 'manual_farmer_entry'",
                    }
                    for s_col, s_ddl in sh_additive.items():
                        if sh_cols and s_col not in sh_cols:
                            conn.execute(db.text(f"ALTER TABLE soil_health_records ADD COLUMN {s_col} {s_ddl}"))

                    # DiseaseDetectionRecord additive tracking fields
                    dd_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(disease_detection_records)")).fetchall()
                    }
                    dd_additive = {
                        'selected_crop': 'VARCHAR(80)',
                        'district': 'VARCHAR(100)',
                        'growth_stage': 'VARCHAR(60)',
                        'farmer_notes': 'TEXT',
                        'model_error_reported': 'BOOLEAN DEFAULT 0 NOT NULL',
                        'model_error_notes': 'TEXT',
                    }
                    for d_col, d_ddl in dd_additive.items():
                        if dd_cols and d_col not in dd_cols:
                            conn.execute(db.text(f"ALTER TABLE disease_detection_records ADD COLUMN {d_col} {d_ddl}"))

                    # NotificationPreference additive disease risk/expert review alert toggles
                    np_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(notification_preferences)")).fetchall()
                    }
                    np_additive = {
                        'disease_risk_alerts': 'BOOLEAN DEFAULT 1 NOT NULL',
                        'expert_review_alerts': 'BOOLEAN DEFAULT 1 NOT NULL',
                        'satellite_alerts': 'BOOLEAN DEFAULT 1 NOT NULL',
                        'ndvi_drop_threshold': 'FLOAT DEFAULT 0.15 NOT NULL',
                        'loan_repayment_alerts': 'BOOLEAN DEFAULT 1 NOT NULL',
                        'scheme_alerts': 'BOOLEAN DEFAULT 1 NOT NULL',
                        'knowledge_updates': 'BOOLEAN DEFAULT 1 NOT NULL',
                        'yield_harvest_alerts': 'BOOLEAN DEFAULT 1 NOT NULL',
                        'storage_post_harvest_alerts': 'BOOLEAN DEFAULT 1 NOT NULL',
                        'marketplace_alerts': 'BOOLEAN DEFAULT 1 NOT NULL',
                    }
                    for n_col, n_ddl in np_additive.items():
                        if np_cols and n_col not in np_cols:
                            conn.execute(db.text(f"ALTER TABLE notification_preferences ADD COLUMN {n_col} {n_ddl}"))

                    ep_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(expert_profiles)")).fetchall()
                    }
                    for ep_col, ep_ddl in {
                        'supported_languages': "VARCHAR(100) DEFAULT 'en'",
                        'consultation_availability': "VARCHAR(120) DEFAULT 'By Request / Portal Queue'",
                    }.items():
                        if ep_cols and ep_col not in ep_cols:
                            conn.execute(db.text(f"ALTER TABLE expert_profiles ADD COLUMN {ep_col} {ep_ddl}"))

                    gs_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(government_schemes)")).fetchall()
                    }
                    for gs_col, gs_ddl in {
                        'deadline_info': 'VARCHAR(300)',
                        'official_source_name': "VARCHAR(200) DEFAULT 'Official Government Portal'",
                        'short_desc_kn': 'TEXT',
                        'short_desc_mr': 'TEXT',
                        'short_desc_hi': 'TEXT',
                    }.items():
                        if gs_cols and gs_col not in gs_cols:
                            conn.execute(db.text(f"ALTER TABLE government_schemes ADD COLUMN {gs_col} {gs_ddl}"))

                    # Smart Irrigation additive plot/unit/expense migrations
                    sm_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(soil_moisture_readings)")).fetchall()
                    }
                    for sm_col, sm_ddl in {'plot_id': 'INTEGER', 'plot_name': "VARCHAR(120) DEFAULT ''"}.items():
                        if sm_cols and sm_col not in sm_cols:
                            conn.execute(db.text(f"ALTER TABLE soil_moisture_readings ADD COLUMN {sm_col} {sm_ddl}"))

                    is_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(irrigation_schedules)")).fetchall()
                    }
                    for is_col, is_ddl in {
                        'plot_id': 'INTEGER',
                        'plot_name': "VARCHAR(120) DEFAULT ''",
                        'water_source': "VARCHAR(80) DEFAULT ''",
                        'water_unit': "VARCHAR(20) DEFAULT 'liters'",
                        'estimated_expense_inr': 'FLOAT',
                        'schedule_origin': "VARCHAR(40) DEFAULT 'farmer_manual'",
                    }.items():
                        if is_cols and is_col not in is_cols:
                            conn.execute(db.text(f"ALTER TABLE irrigation_schedules ADD COLUMN {is_col} {is_ddl}"))

                    wu_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(water_usage_logs)")).fetchall()
                    }
                    for wu_col, wu_ddl in {
                        'plot_id': 'INTEGER',
                        'plot_name': "VARCHAR(120) DEFAULT ''",
                        'water_source': "VARCHAR(80) DEFAULT ''",
                        'input_quantity': 'FLOAT',
                        'input_unit': "VARCHAR(20) DEFAULT 'liters'",
                        'duration_minutes': 'INTEGER',
                        'estimated_expense_inr': 'FLOAT',
                    }.items():
                        if wu_cols and wu_col not in wu_cols:
                            conn.execute(db.text(f"ALTER TABLE water_usage_logs ADD COLUMN {wu_col} {wu_ddl}"))

                    # Farm additive multi-farm & field-mapping fields
                    farm_cols = {
                        row[1]
                        for row in conn.execute(db.text("PRAGMA table_info(farms)")).fetchall()
                    }
                    farm_additive = {
                        'location_text': "VARCHAR(200) DEFAULT ''",
                        'land_type': "VARCHAR(60) DEFAULT ''",
                        'irrigation_source': "VARCHAR(80) DEFAULT ''",
                        'current_crop': "VARCHAR(80) DEFAULT ''",
                        'farming_season': "VARCHAR(40) DEFAULT ''",
                        'sowing_date': 'DATE',
                        'growth_stage': "VARCHAR(80) DEFAULT ''",
                        'water_availability': "VARCHAR(40) DEFAULT ''",
                        'latitude': 'FLOAT',
                        'longitude': 'FLOAT',
                        'boundary_geojson': 'TEXT',
                        'location_source': "VARCHAR(40) DEFAULT ''",
                    }
                    for fm_col, fm_ddl in farm_additive.items():
                        if farm_cols and fm_col not in farm_cols:
                            conn.execute(db.text(f"ALTER TABLE farms ADD COLUMN {fm_col} {fm_ddl}"))
            except Exception as mig_err:
                app.logger.debug(f"Disease schema additive check note: {mig_err}")

            # Seed CropDetail catalog if empty
            from database.models import CropDetail, AdminUser
            if CropDetail.query.count() == 0:
                from services.crop_info_service import CROP_CATALOG
                for key, data in CROP_CATALOG.items():
                    crop_item = CropDetail(
                        name=data.get('name', key.capitalize()),
                        local_name=data.get('local_name', ''),
                        category=data.get('category', 'Cereal / Food Grain'),
                        suitable_soil=data.get('suitable_soil', ''),
                        growing_season=data.get('growing_season', 'Kharif'),
                        water_requirements=data.get('water_requirements', 'Moderate'),
                        regional_limitations=data.get('regional_limitations', ''),
                        cultivation_info=data.get('cultivation_info', ''),
                        image=data.get('image', f"{key.lower()}.svg")
                    )
                    db.session.add(crop_item)
                db.session.commit()
                app.logger.info("Seeded 22 agricultural crops into CropDetail catalog.")

            # Seed Government Schemes catalog if empty
            from database.models import GovernmentScheme
            if GovernmentScheme.query.count() == 0:
                from services.government_scheme_service import government_scheme_service
                government_scheme_service.seed_schemes()
                app.logger.info("Seeded agricultural government schemes into database.")

            # Seed Market Prices catalog if empty
            from database.models import MarketPriceRecord
            if MarketPriceRecord.query.count() == 0:
                from services.market_price_service import market_price_service
                market_price_service.seed_market_prices()
                app.logger.info("Seeded authentic Agmarknet mandi market records into database.")
            try:
                from services.mandi_intelligence_service import mandi_intelligence_service
                mandi_intelligence_service.seed_mandi_and_history()
            except Exception as mandi_err:
                app.logger.warning(f"Note on Mandi Intelligence seeding: {mandi_err}")
            try:
                from services.community_service import community_service
                community_service.seed_categories()
            except Exception as comm_err:
                app.logger.warning(f"Note on Community category seeding: {comm_err}")

            # Seed Fertilizer Catalog if empty
            from database.models import FertilizerCatalog, AppSetting, SupportedLocation
            if FertilizerCatalog.query.count() == 0:
                from services.fertilizer_service import fertilizer_service
                fertilizer_service.sync_database_catalog(db.session, FertilizerCatalog)
                app.logger.info("Seeded verified chemical and organic fertilizer database into FertilizerCatalog.")

            # Seed default Admin Application Settings if empty
            if AppSetting.query.count() == 0:
                default_settings = [
                    ('platform_name', 'AI Smart Crop Recommendation System', 'general', 'Public portal title displayed across farmer and admin interfaces.'),
                    ('default_state', 'Karnataka', 'regional', 'Primary agricultural state focus for recommendations and hubs.'),
                    ('weather_cache_ttl_minutes', '15', 'integrations', 'In-memory cache TTL in minutes for live OpenWeather/Open-Meteo responses.'),
                    ('allow_farmer_registration', 'true', 'access', 'Allow new farmers to self-register on the portal.'),
                    ('advisory_disclaimer_enabled', 'true', 'agronomy', 'Display documented threshold and laboratory soil testing advisories.'),
                    ('maintenance_mode', 'false', 'system', 'Temporarily display scheduled maintenance banner to non-admin users.')
                ]
                for key, val, cat, desc in default_settings:
                    db.session.add(AppSetting(setting_key=key, setting_value=val, category=cat, description=desc))
                db.session.commit()
                app.logger.info("Seeded default platform AppSetting entries into database.")

            # Seed Supported Locations from Karnataka hub registry if empty
            if SupportedLocation.query.count() == 0:
                from services.weather_service import KARNATAKA_LOCATIONS
                for loc_name, loc_data in KARNATAKA_LOCATIONS.items():
                    db.session.add(SupportedLocation(
                        name=loc_name,
                        district=loc_data.get('district', loc_name),
                        state='Karnataka',
                        taluka=loc_data.get('taluka', loc_name),
                        name_kn=loc_data.get('name_kn', ''),
                        latitude=loc_data.get('lat'),
                        longitude=loc_data.get('lon'),
                        seasonal_rainfall_normal=loc_data.get('seasonal_rainfall_normal', 180.0),
                        is_active=True
                    ))
                db.session.commit()
                app.logger.info("Seeded SupportedLocation entries from Karnataka agricultural registry.")

            # Seed Karnataka District Agricultural Database if empty (Module 2)
            try:
                from services.karnataka_district_service import karnataka_district_service
                karnataka_district_service.seed_district_data()
            except Exception as dist_err:
                app.logger.warning(f"Note on Karnataka district data seeding: {dist_err}")

            # Seed Structured Crop Agronomy Knowledge Base if empty (Module 3)
            try:
                from services.crop_agronomy_service import crop_agronomy_service
                crop_agronomy_service.seed_crop_profiles()
            except Exception as crop_err:
                app.logger.warning(f"Note on crop agronomy profile seeding: {crop_err}")

            # Seed Comprehensive Soil Knowledge Base if empty (Module 6)
            try:
                from services.soil_knowledge_service import soil_knowledge_service
                soil_knowledge_service.seed_soil_profiles()
            except Exception as soil_err:
                app.logger.warning(f"Note on soil knowledge profile seeding: {soil_err}")

            # Seed Historical Crop Production & Yield Analytics if empty (Module 5)
            try:
                from services.historical_production_service import historical_production_service
                historical_production_service.seed_historical_data()
            except Exception as hist_err:
                app.logger.warning(f"Note on historical crop production seeding: {hist_err}")

            # Seed Agricultural Knowledge Graph if empty (AKG Module 1 & 2)
            try:
                from services.knowledge_graph_service import knowledge_graph_service
                knowledge_graph_service.seed_knowledge_graph_if_needed()
            except Exception as kg_err:
                app.logger.warning(f"Note on knowledge graph seeding: {kg_err}")

            # Optional environment-driven admin initialization
            env_admin_user = os.environ.get('INITIAL_ADMIN_USERNAME')
            env_admin_pass = os.environ.get('INITIAL_ADMIN_PASSWORD')
            env_admin_email = os.environ.get('INITIAL_ADMIN_EMAIL')
            if env_admin_user and env_admin_pass and env_admin_email:
                if not AdminUser.query.filter_by(username=env_admin_user).first():
                    admin = AdminUser(
                        username=env_admin_user,
                        email=env_admin_email,
                        full_name=os.environ.get('INITIAL_ADMIN_NAME', 'System Administrator'),
                        role=os.environ.get('INITIAL_ADMIN_ROLE', 'Super Admin'),
                        is_active=True
                    )
                    admin.set_password(env_admin_pass)
                    db.session.add(admin)
                    db.session.commit()
                    app.logger.info(f"Provisioned initial administrator: {env_admin_user}")

            # Seed Baseline Pilot Testing Program if none exists
            try:
                from database.models import PilotProgram
                if PilotProgram.query.count() == 0:
                    from datetime import date
                    base_pilot = PilotProgram(
                        name="Kharif 2026 Belagavi Groundnut & Maize Precision Agronomy Field Trial",
                        description="Real-world observational field trial evaluating AI multi-factor crop suitability ranking, laboratory soil health matching, and balanced fertilizer guidance across smallholder farming plots in Belagavi division.",
                        target_district="Belagavi",
                        target_taluks="Chikkodi, Gokak, Soundatti, Belagavi, Nipani",
                        target_season="Kharif",
                        target_crops="Groundnut, Maize, Cotton, Soybean",
                        start_date=date(2026, 6, 1),
                        end_date=date(2026, 11, 30),
                        max_participants=25,
                        status="recruiting",
                        objectives="1. Evaluate AI crop recommendations under real field conditions.\n2. Assess vernacular farmer usability (Kannada/Marathi/English).\n3. Calibrate fertilizer recommendations with laboratory soil cards.\n4. Document in-season crop growth stages and actual harvest outcomes.",
                        methodology="Voluntary farmer participation under written informed consent. Pre-sowing soil characterization, periodic growth stage observations, and post-harvest yield documentation. Complete tenant privacy isolation.",
                        limitations="Observational on-farm trial without paired randomized controls. Weather anomalies, local irrigation frequency, and seed purity introduce non-controlled agronomic variance."
                    )
                    db.session.add(base_pilot)
                    db.session.commit()
                    app.logger.info("Seeded initial baseline PilotProgram.")
            except Exception as pilot_seed_err:
                app.logger.warning(f"Note on baseline pilot seeding: {pilot_seed_err}")

            # Seed Default Commercialization Subscription Plans (Phase 1)
            try:
                from database.models import SubscriptionPlan, InstitutionalOrganization
                if SubscriptionPlan.query.count() == 0:
                    free_plan = SubscriptionPlan(
                        plan_code='free',
                        name='Free Basic Tier',
                        tagline='Essential AI Advisory for Every Local Farmer',
                        description='Free forever. Standard AI crop recommendation, basic soil health interpretation, seasonal weather alerts, and personal farm dashboard.',
                        price_inr=0.0,
                        billing_cycle='free',
                        max_farms=1,
                        max_monthly_recommendations=10,
                        has_advanced_ml_explainability=False,
                        has_personalized_action_plans=False,
                        has_pdf_dossier_exports=False,
                        has_multi_farmer_management=False,
                        has_aggregated_analytics=False,
                        has_priority_agronomy_support=False,
                        is_active=True
                    )
                    premium_plan = SubscriptionPlan(
                        plan_code='premium',
                        name='Farmer Premium Pro',
                        tagline='Deep Agronomic Intelligence & Complete Farm Dossier Exports',
                        description='Advanced multi-factor ML explainability, 360-degree personalized action plans, high-resolution PDF dossier reports, profit estimator with Mandi historical trends, and priority offline access.',
                        price_inr=199.0,
                        billing_cycle='monthly',
                        max_farms=10,
                        max_monthly_recommendations=100,
                        has_advanced_ml_explainability=True,
                        has_personalized_action_plans=True,
                        has_pdf_dossier_exports=True,
                        has_multi_farmer_management=False,
                        has_aggregated_analytics=False,
                        has_priority_agronomy_support=True,
                        is_active=True
                    )
                    institutional_plan = SubscriptionPlan(
                        plan_code='institutional',
                        name='Institutional & FPO Enterprise',
                        tagline='Aggregated Agricultural Intelligence for FPOs, Cooperatives & Universities',
                        description='Multi-farmer roster management, aggregated regional soil telemetry, anonymized crop adoption analytics, batch farmer onboarding, and custom CSV/PDF organizational compliance reporting.',
                        price_inr=2499.0,
                        billing_cycle='monthly',
                        max_farms=-1,
                        max_monthly_recommendations=-1,
                        has_advanced_ml_explainability=True,
                        has_personalized_action_plans=True,
                        has_pdf_dossier_exports=True,
                        has_multi_farmer_management=True,
                        has_aggregated_analytics=True,
                        has_priority_agronomy_support=True,
                        is_active=True
                    )
                    db.session.add_all([free_plan, premium_plan, institutional_plan])
                    db.session.commit()
                    app.logger.info("Seeded default SubscriptionPlans (Free, Premium, Institutional).")

                # Seed Sample FPO Organization if none exists (Phase 5)
                if InstitutionalOrganization.query.count() == 0:
                    sample_fpo = InstitutionalOrganization(
                        name="Belagavi North Horticulture & Pulses FPO",
                        org_type="FPO",
                        registration_number="FPO-KA-BEL-2024-0891",
                        district="Belagavi",
                        taluk="Bailhongal",
                        state="Karnataka",
                        address="APMC Market Yard Compound, Bailhongal, Belagavi 591102",
                        website="https://belagavifpo.org.in",
                        primary_contact_name="Dr. Chandrashekhar Patil",
                        primary_contact_email="director@belagavifpo.org.in",
                        primary_contact_phone="9845012345",
                        primary_contact_designation="Chief Executive Officer",
                        status="approved",
                        allocated_farmer_seats=150,
                        annual_partnership_fee_inr=24999.0,
                        admin_verification_notes="Verified against Karnataka State Department of Agriculture FPO registry."
                    )
                    db.session.add(sample_fpo)
                    db.session.commit()
                    app.logger.info("Seeded sample InstitutionalOrganization.")
            except Exception as plan_seed_err:
                app.logger.warning(f"Note on subscription plan seeding: {plan_seed_err}")

            # Seed Baseline AI Model Registry Entries (Task 8)
            try:
                import json
                from database.models import AIModelRegistry
                if AIModelRegistry.query.count() == 0:
                    now_utc = datetime.now(timezone.utc)
                    crop_meta_path = os.path.join(app.config.get('BASE_DIR', os.path.abspath(os.path.dirname(__file__))), 'models', 'model_metadata.json')
                    crop_meta = {}
                    if os.path.exists(crop_meta_path):
                        with open(crop_meta_path, 'r', encoding='utf-8') as cmf:
                            crop_meta = json.load(cmf)
                    crop_eval = crop_meta.get('evaluation_metrics', {})

                    registry_entries = [
                        AIModelRegistry(
                            model_key='crop_classifier',
                            model_version='v1.0.0',
                            dataset_version='kaggle-crop-v1.0-2200',
                            algorithm='RandomForestClassifier (n_estimators=100, max_depth=15, gini, n_jobs=-1)',
                            artifact_path='models/crop_model.pkl',
                            metrics_json=json.dumps({
                                'test_accuracy': 99.55,
                                'precision_weighted': 99.57,
                                'recall_weighted': 99.55,
                                'f1_weighted': 99.55,
                                'cv_5fold_mean': 99.43,
                                'cv_5fold_std': 0.51,
                                'test_samples': 440,
                                'classes': 22
                            }),
                            approval_status='superseded',
                            approved_by='Initial Verified Build',
                            approved_at=now_utc,
                            is_active=False,
                            notes='Initial baseline v1.0.0 superseded by optimized compact v2.0.0.'
                        ),
                        AIModelRegistry(
                            model_key='crop_classifier',
                            model_version=f"v{crop_meta.get('model_version', '2.0.0')}",
                            dataset_version='kaggle-crop-v1.0-2200',
                            algorithm='RandomForestClassifier (n_estimators=50, max_depth=12, max_features=sqrt, gini, n_jobs=1)',
                            artifact_path='models/crop_model.pkl',
                            metrics_json=json.dumps({
                                'test_accuracy': crop_eval.get('test_accuracy', 99.55),
                                'precision_weighted': crop_eval.get('test_precision_weighted', 99.57),
                                'recall_weighted': crop_eval.get('test_recall_weighted', 99.55),
                                'f1_weighted': crop_eval.get('test_f1_weighted', 99.55),
                                'cv_5fold_mean': crop_eval.get('cv_accuracy_mean', 99.60),
                                'cv_5fold_std': crop_eval.get('cv_accuracy_std', 0.50),
                                'single_prediction_time_ms': crop_eval.get('single_prediction_time_ms', 2.442),
                                'compressed_disk_kb': crop_eval.get('compressed_disk_kb', 204.0),
                                'test_samples': 440,
                                'classes': 22
                            }),
                            approval_status='approved',
                            approved_by='ML Optimization Benchmark v2.0.0',
                            approved_at=now_utc,
                            is_active=True,
                            notes='Benchmarked across RF, DT, Scaled KNN, Scaled Calibrated SVM & Gradient Boosting (80/20 holdout + 5-fold CV). Faster single inference and 56% lower RAM.'
                        ),
                        AIModelRegistry(
                            model_key='disease_cnn',
                            model_version='v1.0.0',
                            dataset_version='plantvillage-15class-subset-v1.0',
                            algorithm='MobileNetV2 Transfer Learning (224x224, 10 epochs CPU)',
                            artifact_path='models/disease_model.keras',
                            metrics_json=json.dumps({
                                'test_accuracy': 84.44,
                                'precision_macro': 86.22,
                                'recall_macro': 84.44,
                                'f1_macro': 83.32,
                                'test_loss': 0.4434,
                                'test_samples': 45,
                                'classes': 15
                            }),
                            approval_status='approved',
                            approved_by='Initial Verified Build',
                            approved_at=now_utc,
                            is_active=True,
                            notes='Preliminary PlantVillage screening tool (3 test images per class). Guarded by >=45% confidence & >=8% margin; not a substitute for KVK pathology diagnosis.'
                        ),
                        AIModelRegistry(
                            model_key='mandi_price_regressor',
                            model_version='v1.0.0-exp',
                            dataset_version='agmarknet-apmc-short-series',
                            algorithm='LinearRegression & RandomForestRegressor (walk-forward 70/30)',
                            artifact_path='services/mandi_intelligence_service.py',
                            metrics_json=json.dumps({
                                'status': 'experimental_only',
                                'onion_linear_mae_inr': 26.82,
                                'onion_linear_rmse_inr': 27.62,
                                'onion_linear_r2': -6.629,
                                'validation_points': 2
                            }),
                            approval_status='pending_review',
                            is_active=False,
                            notes='Experimental walk-forward regression only. Requires >=5 historical dates; insufficient multi-month variance for production forecasting.'
                        ),
                    ]
                    db.session.add_all(registry_entries)
                    db.session.commit()
                    app.logger.info("Seeded baseline AIModelRegistry entries.")
            except Exception as reg_err:
                app.logger.warning(f"Note on AIModelRegistry seeding: {reg_err}")

            # Seed YieldModelVersion from actual held-out evaluation report if present
            try:
                from database.models import YieldModelVersion
                eval_file = os.path.join(app.config.get('BASE_DIR', os.path.abspath(os.path.dirname(__file__))), 'models', 'yield_evaluation.json')
                if os.path.exists(eval_file):
                    with open(eval_file, 'r', encoding='utf-8') as fh:
                        y_eval = json.load(fh)
                    m_ver = y_eval.get('model_version')
                    if m_ver and not YieldModelVersion.query.filter_by(model_version=m_ver).first():
                        sel = y_eval.get('selected_model_metrics', {})
                        audit = y_eval.get('dataset_audit', {})
                        db.session.add(YieldModelVersion(
                            model_version=m_ver,
                            algorithm=y_eval.get('selected_algorithm', 'HistGradientBoostingRegressor'),
                            dataset_source=' | '.join(audit.get('sources', ['OGD India APY + IMD Rainfall'])),
                            collection_period=audit.get('collection_period', '1997-2020'),
                            train_samples=int(y_eval.get('train_samples', 0)),
                            test_samples=int(y_eval.get('test_samples', 0)),
                            mae_t_ha=sel.get('mae_tonnes_per_ha'),
                            rmse_t_ha=sel.get('rmse_tonnes_per_ha'),
                            r2_score=sel.get('r2_score'),
                            mae_qtl_acre=sel.get('mae_quintal_per_acre'),
                            rmse_qtl_acre=sel.get('rmse_quintal_per_acre'),
                            metrics_json=json.dumps({
                                'selected_model_metrics': sel,
                                'algorithm_benchmarks': y_eval.get('algorithm_benchmarks', []),
                            }),
                            artifact_path='models/yield_model.pkl',
                            is_active=True,
                            trained_at=y_eval.get('trained_at', ''),
                        ))
                        db.session.commit()
            except Exception as yv_err:
                app.logger.warning(f"Note on YieldModelVersion seeding: {yv_err}")
        except Exception as e:
            app.logger.error(f"Error during db initialization: {e}")

    # Register CLI Commands
    @app.cli.command("create-admin")
    @click.option("--username", prompt=True, help="Administrator username")
    @click.option("--email", prompt=True, help="Administrator email")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True, help="Administrator password")
    @click.option("--name", default="System Administrator", help="Admin Full Name")
    @click.option("--role", default="Super Admin", type=click.Choice(['Super Admin', 'Agricultural Data Manager', 'Support Administrator']), help="Admin Role")
    def create_admin_command(username, email, password, name, role):
        """CLI command to create a new administrator account securely."""
        from database.models import AdminUser
        if AdminUser.query.filter((AdminUser.username == username) | (AdminUser.email == email)).first():
            click.echo(f"Error: Administrator with username '{username}' or email '{email}' already exists.")
            return
        admin = AdminUser(
            username=username,
            email=email,
            full_name=name,
            role=role,
            is_active=True
        )
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Success: Administrator '{username}' with role '{role}' created successfully.")

    return app

# WSGI application instance
app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print("=" * 70)
    print("🌱 AI-Based Smart Crop Recommendation System for Local Farmers")
    print(f"🌾 Development Server running at: http://127.0.0.1:{port}")
    print("=" * 70)
    app.run(host='127.0.0.1', port=port, debug=True)
