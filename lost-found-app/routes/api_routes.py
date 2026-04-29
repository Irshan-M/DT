"""
API Routes - RESTful endpoints for the application
"""

from flask import Blueprint, jsonify, request

api_bp = Blueprint('api', __name__, url_prefix='/api')

# This file contains API route handlers
# Main routes are in app.py for simplicity