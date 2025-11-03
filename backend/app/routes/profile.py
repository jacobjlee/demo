from flask import Blueprint, request, jsonify, abort
from ..services.profile_service import ProfileService

bp = Blueprint("profile", __name__, url_prefix="/api/profile")

def current_user_id() -> int:
    """
    Read current user id from X-User-Id header (or fallback to ?user_id).
    401 if missing, 400 if not an integer.
    """
    uid = request.headers.get("X-User-Id") or request.args.get("user_id")
    if not uid:
        abort(401, description="Unauthorized: missing X-User-Id")
    try:
        return int(uid)
    except ValueError:
        abort(400, description="Bad Request: invalid X-User-Id")

@bp.get("")
@bp.get("/")
def get_profile():
    uid = current_user_id()
    data = ProfileService.getProfile(uid)
    return jsonify(data), 200

@bp.put("")
@bp.put("/")
def update_preferences():
    uid = current_user_id()
    payload = request.get_json(force=True) or {}
    try:
        ProfileService.updatePreferences(uid, payload)
        return ("", 204)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
