# app/models/wardrobe.py
from datetime import datetime
from sqlalchemy.dialects.postgresql import JSONB
from app.extensions import db
import json

class WardrobeItem(db.Model):
    __tablename__ = "wardrobe_items"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), index=True, nullable=False)
    sku = db.Column(db.String(64))
    name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(64))
    color = db.Column(db.String(32))
    size = db.Column(db.String(32))
    material = db.Column(db.String(64))
    price = db.Column(db.Numeric(10, 2))
    is_clean = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.Index("ix_wardrobe_uid_sku_name", "user_id", "sku", "name"),)

    def to_dict(self) -> dict:
        return {
            "id": self.id, "user_id": self.user_id,
            "sku": self.sku, "name": self.name,
            "category": self.category, "color": self.color,
            "size": self.size, "material": self.material,
            "price": float(self.price) if self.price is not None else None,
            "is_clean": bool(self.is_clean),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

class SavedOutfit(db.Model):
    __tablename__ = "saved_outfits"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), index=True, nullable=False)
    name = db.Column(db.String(255))
    
    item_ids_json = db.Column(db.Text, nullable=False)
    
    snapshot = db.Column(JSONB)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
