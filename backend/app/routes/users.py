from flask import Blueprint, request, jsonify
from app.services.user_service import (
    create_base_user, create_blogger_user, create_retailer_user,
    authenticate_user, get_user_by_id, activate_user, 
    deactivate_user, update_user_profile
)

users_bp = Blueprint("users", __name__, url_prefix="/api/users")

@users_bp.route("/register", methods=["POST"])
def register():
    """Register a new base user or tech user"""
    data = request.get_json()
    
    email = data.get("email")
    password = data.get("password")
    display_name = data.get("display_name")
    role = data.get("role", "user")  # Get role from request
    locale = data.get("locale", "en_US")
    timezone = data.get("timezone", "UTC")
    
    if not email or not password or not display_name:
        return jsonify({"error": "Missing required fields"}), 400
    
    # Create tech user if role is tech, otherwise create base user
    if role == "tech":
        from app.services.user_service import create_tech_user
        user = create_tech_user(email, password, display_name, locale, timezone)
    else:
        user = create_base_user(email, password, display_name, locale, timezone)
    
    if not user:
        return jsonify({"error": "User already exists"}), 400
    
    return jsonify({
        "message": "User registered successfully",
        "user": user.to_dict()
    }), 201


@users_bp.route("/register/blogger", methods=["POST"])
def register_blogger():
    """Register a new blogger user"""
    data = request.get_json()
    
    email = data.get("email")
    password = data.get("password")
    display_name = data.get("display_name")
    preferred_dress_codes = data.get("preferred_dress_codes", [])
    allowed_exclusions = data.get("allowed_exclusions", [])
    clean_only_default = data.get("clean_only_default", False)
    
    if not email or not password or not display_name:
        return jsonify({"error": "Missing required fields"}), 400
    
    user = create_blogger_user(
        email, password, display_name,
        preferred_dress_codes=preferred_dress_codes,
        allowed_exclusions=allowed_exclusions,
        clean_only_default=clean_only_default
    )
    
    if not user:
        return jsonify({"error": "User already exists"}), 400
    
    return jsonify({
        "message": "Blogger registered successfully",
        "user": user.to_dict()
    }), 201


@users_bp.route("/register/retailer", methods=["POST"])
def register_retailer():
    """Register a new retailer user"""
    data = request.get_json()
    
    email = data.get("email")
    password = data.get("password")
    display_name = data.get("display_name")
    shop_name = data.get("shop_name")
    retailer_id = data.get("retailer_id")  # Optional
    business_type = data.get("business_type")
    product_categories = data.get("product_categories", [])
    subscription_tier = data.get("subscription_tier", "basic")
    
    if not email or not password or not display_name or not shop_name:
        return jsonify({"error": "Missing required fields"}), 400
    
    user = create_retailer_user(
        email, password, display_name, shop_name,
        retailer_id=retailer_id,
        business_type=business_type,
        product_categories=product_categories,
        subscription_tier=subscription_tier
    )
    
    if not user:
        return jsonify({"error": "User or retailer ID already exists"}), 400
    
    return jsonify({
        "message": "Retailer registered successfully",
        "user": user.to_dict()
    }), 201


@users_bp.route("/login", methods=["POST"])
def login():
    """Login for all user types"""
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")
    
    if not email or not password:
        return jsonify({"error": "Missing email or password"}), 400
    
    user = authenticate_user(email, password)
    if not user:
        return jsonify({"error": "Invalid email or password"}), 401
    
    return jsonify({
        "message": "Login successful",
        "user": user.to_dict()
    }), 200


@users_bp.route("/<user_id>", methods=["GET"])
def get_user(user_id):
    """Get user information by user_id"""
    user = get_user_by_id(user_id)
    
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    return jsonify({"user": user.to_dict()}), 200


@users_bp.route("/<user_id>", methods=["PUT"])
def update_user(user_id):
    """Update user profile"""
    data = request.get_json()
    
    email = data.get("email")
    display_name = data.get("display_name")
    locale = data.get("locale")
    timezone = data.get("timezone")
    
    user = update_user_profile(user_id, email, display_name, locale, timezone)
    
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    return jsonify({
        "message": "User updated successfully",
        "user": user.to_dict()
    }), 200


@users_bp.route("/<user_id>/activate", methods=["POST"])
def activate_user_account(user_id):
    """Activate a user account"""
    success = activate_user(user_id)
    
    if not success:
        return jsonify({"error": "User not found"}), 404
    
    return jsonify({"message": "User activated successfully"}), 200


@users_bp.route("/<user_id>/deactivate", methods=["POST"])
def deactivate_user_account(user_id):
    """Deactivate a user account"""
    success = deactivate_user(user_id)
    
    if not success:
        return jsonify({"error": "User not found"}), 404
    
    return jsonify({"message": "User deactivated successfully"}), 200
