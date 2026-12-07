"""
Flask Extensions Module
Centralizes extensions instantiation to completely avoid circular import dependencies.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS

db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()
cors = CORS()

# Setup login manager configurations
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access your farmer dashboard.'
login_manager.login_message_category = 'info'
login_manager.session_protection = 'strong'
