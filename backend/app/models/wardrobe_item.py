from datetime import datetime, timezone
from sqlalchemy import func
from app.extensions import db

class WardrobeItem(db.Model):
    __tablename__ = "wardrobe_items"
    id = db.Column(db.Integer, primary_key=True)
    
    user_id = db.Column(db.String(64), index=True, nullable=False)

    
    category = db.Column(db.String(50), nullable=False)
    color = db.Column(db.String(30))
    material = db.Column(db.String(50))
    size = db.Column(db.String(20))
    is_clean = db.Column(db.Boolean, default=True, nullable=False)

    
    sku = db.Column(db.String(64))
    name = db.Column(db.String(255))
    price = db.Column(db.Numeric(10, 2))

    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now())
    updated_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "category": self.category,
            "color": self.color,
            "material": self.material,
            "size": self.size,
            "is_clean": self.is_clean,
            "sku": self.sku,
            "name": self.name,
            "price": float(self.price) if self.price is not None else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
