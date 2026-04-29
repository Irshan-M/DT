"""
Refound Application Configuration
"""

import os

# Secret key for sessions
SECRET_KEY = 'refound-secret-key-2024-campus-lost-found'

# Database
DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'database.db')

# Upload settings
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Flask settings
DEBUG = True
TESTING = False

# Session settings
SESSION_COOKIE_SECURE = False
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

# Application info
APP_NAME = 'Refound'
APP_TAGLINE = 'Campus Lost & Found'