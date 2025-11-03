from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, JSON
from sqlalchemy.ext.mutable import MutableList
from app.extensions import db

class StyleProfile(db.Model):
    __tablename__ = "style_profiles"

    id = db.Column(db.Integer, primary_key = True)
    user_id = db.Column(db.Integer, unique=True, nullable=False)
    
    # Basic Preferences
    style = db.Column(db.String(80))
    
    # Color Preference
    pref_colors  = db.Column(MutableList.as_mutable(JSON), default=list, nullable=True)
    avoid_colors = db.Column(MutableList.as_mutable(JSON), default=list, nullable=True)
    
    # Budget
    budget_min = db.Column(db.Float)
    budget_max = db.Column(db.Float)
    
    # Size
    top_size    = db.Column(db.String(20))
    bottom_size = db.Column(db.String(20))

    created_at = db.Column(db.DateTime(timezone=True),
                           default=lambda: datetime.now(timezone.utc),
                           nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True),
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc),
                           nullable=False)
    
    __table_constraints__ = (
        CheckConstraint("budget_min IS NULL OR budget_min >= 0", name="ck_sp_budget_min_nonneg"),
        CheckConstraint("budget_max IS NULL OR budget_max >= 0", name="ck_sp_budget_max_nonneg"),
        CheckConstraint("(budget_min IS NULL) OR (budget_max IS NULL) OR (budget_min <= budget_max)",
                        name="ck_sp_budget_range"),
    )

    def to_dict(self):
        def iso(dt):
            return dt.astimezone(timezone.utc).isoformat() if dt else None
        return {
            "id": self.id,
            "user_id": self.user_id,
            "style": self.style,
            "prefColors": list(self.pref_colors or []),
            "avoidColors": list(self.avoid_colors or []),
            "budgetMin": self.budget_min,
            "budgetMax": self.budget_max,
            "topSize": self.top_size,
            "bottomSize": self.bottom_size,
            "createdAt": iso(self.created_at),
            "updatedAt": iso(self.updated_at),
        }