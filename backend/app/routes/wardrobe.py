from flask import Blueprint, request, jsonify, abort
from app.extensions import db
from app.models.wardrobe_item import WardrobeItem
from app.services.wardrobe_service import WardrobeService
import json

bp = Blueprint("wardrobe", __name__, url_prefix="/api/wardrobe")

def current_user_id_str() -> str:
    uid = request.headers.get("X-User-Id") or request.args.get("user_id")
    if not uid:
        abort(401, description="Unauthorized: missing X-User-Id or ?user_id")
    return str(uid)

def _parse_bool(v, default=False):
    if v is None: return default
    return str(v).strip().lower() in {"1","true","yes","y","on"}

@bp.post("/items")
def create_item():
    uid = current_user_id_str()
    data = request.get_json(force=True) or {}
    it = WardrobeItem(
        user_id=uid,
        sku=data.get("sku"),
        name=data.get("name"),
        category=data.get("category"),
        color=data.get("color"),
        size=data.get("size"),
        material=data.get("material"),
        price=data.get("price"),
        is_clean=bool(data.get("is_clean", True)),
    )
    db.session.add(it)
    db.session.commit()
    return jsonify(it.to_dict()), 201

@bp.get("/items")
def list_items():
    uid = current_user_id_str()
    clean_only = _parse_bool(request.args.get("cleanOnly"), default=False)
    items = WardrobeService.listItems(uid, clean_only)  # userId 改为 str 也可
    return jsonify([it.to_dict() for it in items]), 200

@bp.post("/save-outfit")
def save_outfit():
    uid = current_user_id_str()
    data = request.get_json(force=True) or {}
    try:
        result = WardrobeService.saveOutfit(uid, data)
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400

@bp.post("/items/batch")
def batch_create_items():
    """Create multiple wardrobe items at once. Returns list of created item IDs."""
    uid = current_user_id_str()
    data = request.get_json(force=True) or {}
    items = data.get("items", [])
    
    if not isinstance(items, list) or len(items) == 0:
        return jsonify({"error": "items array is required"}), 400
    
    try:
        item_ids = WardrobeService.addItemsFromOutfit(uid, items)
        return jsonify({"itemIds": item_ids, "count": len(item_ids)}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@bp.get("/last-saved")
def last_saved():
    uid = current_user_id_str()
    rec = WardrobeService.getLastSaved(uid)
    if not rec:
        return jsonify(None), 200
    try:
        item_ids = json.loads(rec.item_ids_json or "[]")
    except Exception:
        item_ids = []
    return jsonify({
        "id": rec.id,
        "name": rec.name,
        "itemIds": item_ids,
        "createdAt": rec.created_at.isoformat() if rec.created_at else None,
    }), 200

@bp.get("/outfits")
def list_outfits():
    """Get all saved outfits for the current user."""
    uid = current_user_id_str()
    outfits = WardrobeService.listSavedOutfits(uid)
    
    # Convert to response format
    result = []
    for outfit in outfits:
        # Parse item_ids_json - it may be just an array or an object with additional fields
        item_ids = []
        image_url = None
        explanation = None
        
        try:
            parsed = json.loads(outfit.item_ids_json or "[]")
            if isinstance(parsed, dict):
                # New format: {"itemIds": [...], "image_url": "...", "explanation": "..."}
                item_ids = parsed.get("itemIds", [])
                image_url = parsed.get("image_url")
                explanation = parsed.get("explanation")
            else:
                # Old format: just an array of IDs
                item_ids = parsed if isinstance(parsed, list) else []
        except Exception:
            item_ids = []
        
        # Get wardrobe items details
        # Use native SQL to avoid querying non-existent columns (material, size)
        items_detail = []
        if item_ids:
            from sqlalchemy import inspect, text
            inspector = inspect(db.engine)
            
            # Get actual columns that exist in the database
            actual_columns = [col['name'] for col in inspector.get_columns('wardrobe_items')]
            
            # Build SELECT statement with only existing columns
            # Always include id for identification
            select_cols = ['id']
            for col in ['user_id', 'category', 'color', 'is_clean', 'sku', 'name', 'price', 'created_at', 'updated_at']:
                if col in actual_columns:
                    select_cols.append(col)
            
            cols_str = ', '.join(select_cols)
            placeholders = ', '.join([f':id_{i}' for i in range(len(item_ids))])
            
            # Check user_id type
            wardrobe_columns = {col['name']: col for col in inspector.get_columns('wardrobe_items')}
            wardrobe_user_id_type = str(wardrobe_columns.get('user_id', {}).get('type', ''))
            if 'INTEGER' in wardrobe_user_id_type.upper() or 'INT' in wardrobe_user_id_type.upper():
                try:
                    query_user_id = int(uid)
                except (ValueError, TypeError):
                    query_user_id = 1
            else:
                query_user_id = uid
            
            sql = f"""
                SELECT {cols_str}
                FROM wardrobe_items
                WHERE id IN ({placeholders}) AND user_id = :user_id
            """
            
            params = {f'id_{i}': item_ids[i] for i in range(len(item_ids))}
            params['user_id'] = query_user_id
            
            query_result = db.session.execute(text(sql), params)
            rows = query_result.fetchall()
            
            # Convert to dict format
            for row in rows:
                item_dict = {}
                for idx, col_name in enumerate(select_cols):
                    value = row[idx]
                    # Convert Decimal to float for price
                    if col_name == 'price' and value is not None:
                        value = float(value)
                    # Convert datetime to ISO format
                    if col_name in ['created_at', 'updated_at'] and value is not None:
                        if hasattr(value, 'isoformat'):
                            value = value.isoformat()
                    item_dict[col_name] = value
                
                items_detail.append(item_dict)
        
        result.append({
            "id": outfit.id,
            "name": outfit.name,
            "itemIds": item_ids,
            "items": items_detail,
            "image_url": image_url,
            "explanation": explanation,
            "createdAt": outfit.created_at.isoformat() if outfit.created_at else None,
        })
    
    return jsonify(result), 200
