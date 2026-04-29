"""
Auth Routes - Login, Register, Logout
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# This file contains auth route handlers
# Main routes are in app.py for simplicity