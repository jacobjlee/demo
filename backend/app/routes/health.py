# app/routes/health.py
from flask import Blueprint, jsonify
from datetime import datetime, timezone

health_bp = Blueprint("health", __name__)

@health_bp.get("/health")
def health_check():
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "flask-health-check"
    }), 200

@health_bp.get("/")
def home():
    return jsonify({
        "message": "Welcome to AI Outfit API",
        "endpoints": {
            "health": "/health",
            "home": "/"
        }
    }), 200
