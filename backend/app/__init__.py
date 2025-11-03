# app/__init__.py
import os
from dotenv import load_dotenv
from flask import Flask

from app.extensions import db

def create_app():
    """
    Application factory for Flask.
    """
    # Load backend/.env
    load_dotenv()

    app = Flask(__name__)

    # Database config (PostgreSQL)
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASS')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    # Avoid occasional "connection closed" errors
    app.config.setdefault("SQLALCHEMY_ENGINE_OPTIONS", {"pool_pre_ping": True})

    db.init_app(app)

    # --- Register blueprints (routes) ---
    from app.routes.health import health_bp
    from app.routes.users import users_bp
    from app.routes.recommendations import reco_bp
    from app.routes.user_platform import bp as user_platform_bp
    from app.routes.wardrobe import bp as wardrobe_bp



    
    app.register_blueprint(health_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(reco_bp)
    app.register_blueprint(user_platform_bp)
    app.register_blueprint(wardrobe_bp)

    # --- Import model modules so create_all() can see all tables ---
    # Catalog & recommendation related models
    from app.models import catalog         # noqa: F401
    from app.models import reco            # noqa: F401  # includes OutfitSelection/StylePreference

    # Create tables
    with app.app_context():
        db.create_all()

    return app
