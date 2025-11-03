from flask import Blueprint, request, jsonify

bp = Blueprint("user_platform", __name__, url_prefix="/api/user")

from .wardrobe import bp as wardrobe_bp
from .profile  import bp as profile_bp
from app.services.user_platform_service import UserPlatformService

bp = Blueprint("user_platform", __name__, url_prefix="/api/user")
bp.register_blueprint(wardrobe_bp)  
bp.register_blueprint(profile_bp)   

def current_user_id() -> int:
    """
    Read current user id from header X-User-Id or query ?user_id.
    Raise 401 if missing, 400 if not an integer.
    """
    uid = request.headers.get("X-User-Id") or request.args.get("user_id")
    if not uid:
        abort(401, description="Unauthorized: missing X-User-Id")
    try:
        return int(uid)
    except ValueError:
        abort(400, description="Bad Request: invalid X-User-Id")

@bp.get("/me")
def get_me():
    uid = current_user_id()
    
    raw_clean = request.args.get("cleanOnly", "false")
    clean_only = str(raw_clean).strip().lower() in {"1", "true", "yes", "y", "on"}

    raw_limit = request.args.get("limit")
    if raw_limit is not None:
        try:
            limit = int(raw_limit)
            if limit <= 0:
                return jsonify({"error": "limit must be a positive integer"}), 400
        except ValueError:
            return jsonify({"error": "limit must be an integer"}), 400
    else:
        limit = None

    try:
        data = UserPlatformService.get_me(uid, clean_only, limit)
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
