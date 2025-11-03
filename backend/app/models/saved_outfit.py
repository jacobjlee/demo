from datetime import datetime, timezone
from app.extensions import db
from sqlalchemy import func

class SavedOutfit(db.Model):
    __tablename__ = "saved_outfits"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(64), index=True, nullable=False)
    name = db.Column(db.String(80))

    item_ids_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True),
                           default=lambda: datetime.now(timezone.utc),server_default=func.now(),
                           nullable=False)
    
    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "item_ids_json": self.item_ids_json,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
