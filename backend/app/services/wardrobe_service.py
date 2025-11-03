from typing import Any, List, Optional, Dict
from app.extensions import db
from app.models.wardrobe_item import WardrobeItem
from app.models.saved_outfit import SavedOutfit
import json

class WardrobeService:
    @staticmethod
    def listItems(userId: str, cleanOnly: bool) -> List[WardrobeItem]:
        q = WardrobeItem.query.filter_by(user_id=userId)
        if cleanOnly:
            q = q.filter_by(is_clean=True)
        return q.order_by(WardrobeItem.id.desc()).all()

    @staticmethod
    def saveOutfit(userId: str, outfit: Dict[str, Any]):
        """
        outfit:
        {
          "itemIds": [1,2,3],
          "name": "work set",
          "image_url": "https://...",
          "explanation": "This outfit is..."
        }
        Stores image_url and explanation in item_ids_json as JSON.
        """
        raw_ids = outfit.get("itemIds") or outfit.get("item_ids")
        if not isinstance(raw_ids, list) or len(raw_ids) == 0:
            raise ValueError("itemIds (list) required")

        try:
            item_ids = [int(x) for x in raw_ids]
        except Exception:
            raise ValueError("itemIds must be integers")

        # 去重
        seen = set()
        unique_ids = [x for x in item_ids if not (x in seen or seen.add(x))]

        # 校验所有 item 都属于该用户
        # Check user_id type for wardrobe_items table
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        wardrobe_user_id = userId
        try:
            wardrobe_columns = {col['name']: col for col in inspector.get_columns('wardrobe_items')}
            wardrobe_user_id_type = str(wardrobe_columns.get('user_id', {}).get('type', ''))
            if 'INTEGER' in wardrobe_user_id_type.upper() or 'INT' in wardrobe_user_id_type.upper():
                try:
                    wardrobe_user_id = int(userId)
                except (ValueError, TypeError):
                    wardrobe_user_id = 1
        except Exception:
            pass
        
        rows = (
            db.session.query(WardrobeItem.id)
            .filter(WardrobeItem.user_id == wardrobe_user_id, WardrobeItem.id.in_(unique_ids))
            .all()
        )
        owned_ids = {r[0] for r in rows}
        missing = [i for i in unique_ids if i not in owned_ids]

        if missing:
            return {"ok": False, "missingItemIds": missing, "action": "redirect_shop"}

        # Store itemIds, image_url, and explanation in JSON format
        outfit_data = {
            "itemIds": unique_ids,
        }
        # Add optional fields if provided
        if outfit.get("image_url"):
            outfit_data["image_url"] = outfit["image_url"]
        if outfit.get("explanation"):
            outfit_data["explanation"] = outfit["explanation"]

        # Check if user_id column is integer or string in the database
        from sqlalchemy import inspect, text
        inspector = inspect(db.engine)
        
        try:
            saved_outfits_columns = {col['name']: col for col in inspector.get_columns('saved_outfits')}
            user_id_col_type = str(saved_outfits_columns.get('user_id', {}).get('type', ''))
            
            # If user_id is integer type in DB, we need to handle it differently
            if 'INTEGER' in user_id_col_type.upper() or 'INT' in user_id_col_type.upper():
                # Database expects integer, but we have string "anonymous"
                # Use a default integer ID for anonymous users, or use native SQL with cast
                # For now, try to convert to int, or use 0 as default
                try:
                    user_id_value = int(userId)
                except (ValueError, TypeError):
                    # If userId is not numeric (e.g., "anonymous"), use 0 or 1 as default
                    user_id_value = 1  # Default anonymous user ID
                    print(f"[WARDROBE] user_id is integer type but userId='{userId}' is not numeric, using default={user_id_value}")
                
                # Use native SQL to insert
                sql = """
                    INSERT INTO saved_outfits (user_id, name, item_ids_json, created_at)
                    VALUES (:user_id, :name, :item_ids_json, NOW())
                    RETURNING id
                """
                result = db.session.execute(text(sql), {
                    'user_id': user_id_value,
                    'name': outfit.get("name") or None,
                    'item_ids_json': json.dumps(outfit_data),
                })
                outfit_id = result.scalar()
                db.session.commit()
                return {"ok": True, "outfitId": outfit_id, "action": "none"}
            else:
                # user_id is string type, use ORM normally
                record = SavedOutfit(
                    user_id=userId,
                    name=(outfit.get("name") or None),
                    item_ids_json=json.dumps(outfit_data),
                )
                db.session.add(record)
                db.session.commit()
                return {"ok": True, "outfitId": record.id, "action": "none"}
        except Exception as e:
            # Fallback: try ORM first, if it fails, try with integer default
            print(f"[WARDROBE] Error checking column type, trying fallback: {e}")
            try:
                record = SavedOutfit(
                    user_id=userId,
                    name=(outfit.get("name") or None),
                    item_ids_json=json.dumps(outfit_data),
                )
                db.session.add(record)
                db.session.commit()
                return {"ok": True, "outfitId": record.id, "action": "none"}
            except Exception as e2:
                # If ORM fails, try with integer user_id
                print(f"[WARDROBE] ORM failed, trying with integer user_id: {e2}")
                try:
                    user_id_value = int(userId) if userId.isdigit() else 1
                    sql = """
                        INSERT INTO saved_outfits (user_id, name, item_ids_json, created_at)
                        VALUES (:user_id, :name, :item_ids_json, NOW())
                        RETURNING id
                    """
                    result = db.session.execute(text(sql), {
                        'user_id': user_id_value,
                        'name': outfit.get("name") or None,
                        'item_ids_json': json.dumps(outfit_data),
                    })
                    outfit_id = result.scalar()
                    db.session.commit()
                    return {"ok": True, "outfitId": outfit_id, "action": "none"}
                except Exception as e3:
                    raise ValueError(f"Failed to save outfit: {e3}")

    @staticmethod
    def _get_user_id_for_db(userId: str) -> any:
        """Convert userId to appropriate type based on database schema."""
        from sqlalchemy import inspect
        try:
            inspector = inspect(db.engine)
            saved_outfits_columns = {col['name']: col for col in inspector.get_columns('saved_outfits')}
            user_id_col_type = str(saved_outfits_columns.get('user_id', {}).get('type', ''))
            
            if 'INTEGER' in user_id_col_type.upper() or 'INT' in user_id_col_type.upper():
                # Database expects integer
                try:
                    return int(userId)
                except (ValueError, TypeError):
                    return 1  # Default for non-numeric userId like "anonymous"
            else:
                # Database expects string
                return userId
        except Exception:
            # Fallback: try to convert to int, otherwise use as string
            try:
                return int(userId)
            except (ValueError, TypeError):
                return userId
    
    @staticmethod
    def getLastSaved(userId: str) -> Optional[SavedOutfit]:
        db_user_id = WardrobeService._get_user_id_for_db(userId)
        return (
            SavedOutfit.query
            .filter_by(user_id=db_user_id)
            .order_by(SavedOutfit.id.desc())
            .first()
        )
    
    @staticmethod
    def addItemsFromOutfit(userId: str, items: List[Dict[str, Any]]) -> List[int]:
        """
        Add items from a recommended outfit to user's wardrobe.
        Returns list of wardrobe_item IDs (always creates new items).
        
        items: List of item dicts with name, category, color, price, etc.
        Each item will be created as a new wardrobe_item with an auto-generated ID.
        """
        import uuid
        
        wardrobe_item_ids = []
        
        for item in items:
            name = item.get("name", "")
            category = item.get("category", "")
            
            if not name or not category:
                print(f"[WARDROBE] Skipping item with missing name or category: {item}")
                continue
            
            # Generate a SKU if not provided (for storage, but we don't check duplicates)
            sku = item.get("sku")
            if not sku:
                # Generate a simple unique SKU using UUID
                sku = f"RECO-{uuid.uuid4().hex[:12].upper()}"
            
            # Always create new wardrobe item (don't check for duplicates)
            # Only insert columns that actually exist in the database table
            # Check actual table structure and only use existing columns
            from sqlalchemy import inspect, text
            
            # Inspect the actual database table structure
            inspector = inspect(db.engine)
            actual_columns = [col['name'] for col in inspector.get_columns('wardrobe_items')]
            print(f"[WARDROBE] Actual columns in wardrobe_items table: {actual_columns}")
            
            # Check user_id column type and convert if needed
            wardrobe_user_id_value = userId
            if 'user_id' in actual_columns:
                wardrobe_columns = {col['name']: col for col in inspector.get_columns('wardrobe_items')}
                wardrobe_user_id_type = str(wardrobe_columns.get('user_id', {}).get('type', ''))
                if 'INTEGER' in wardrobe_user_id_type.upper() or 'INT' in wardrobe_user_id_type.upper():
                    try:
                        wardrobe_user_id_value = int(userId)
                    except (ValueError, TypeError):
                        wardrobe_user_id_value = 1  # Default for non-numeric userId
            
            # Build insert with only columns that exist in the database
            insert_values = {}
            possible_values = {
                'user_id': wardrobe_user_id_value,
                'name': name,
                'category': category,
                'is_clean': True,
            }
            
            # Only add columns that exist in the database
            for col, val in possible_values.items():
                if col in actual_columns:
                    insert_values[col] = val
            
            # Optional fields - only add if column exists and value is provided
            if 'color' in actual_columns and item.get("color"):
                insert_values['color'] = item.get("color")
            if 'price' in actual_columns and item.get("price") is not None:
                insert_values['price'] = item.get("price")
            if 'sku' in actual_columns:
                insert_values['sku'] = sku
            
            if not insert_values:
                print(f"[WARDROBE] ERROR: No valid columns found for insertion!")
                continue
            
            # Use text SQL to insert only the columns we specify
            columns_str = ', '.join(insert_values.keys())
            values_str = ', '.join([f':{k}' for k in insert_values.keys()])
            
            # PostgreSQL syntax for returning ID
            sql = f"""
                INSERT INTO wardrobe_items ({columns_str}) 
                VALUES ({values_str}) 
                RETURNING id
            """
            
            result = db.session.execute(text(sql), insert_values)
            new_item_id = result.scalar()
            db.session.flush()
            
            wardrobe_item_ids.append(new_item_id)
            print(f"[WARDROBE] Created new wardrobe item: {name} (id={new_item_id})")
        
        # Commit all new items at once
        db.session.commit()
        return wardrobe_item_ids
    
    @staticmethod
    def listSavedOutfits(userId: str) -> List[SavedOutfit]:
        """Get all saved outfits for a user, ordered by most recent first."""
        db_user_id = WardrobeService._get_user_id_for_db(userId)
        return (
            SavedOutfit.query
            .filter_by(user_id=db_user_id)
            .order_by(SavedOutfit.id.desc())
            .all()
        )