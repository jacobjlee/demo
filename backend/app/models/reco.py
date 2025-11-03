# app/models/reco.py
from datetime import datetime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import func
from app.extensions import db

# Note: WardrobeItem is defined in wardrobe_item.py to avoid table definition conflicts

# User style preference (unique by user_id to avoid duplicates)
class StylePreference(db.Model):
    __tablename__ = "style_preferences"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), unique=True, index=True, nullable=False)  # ★ unique
    budget = db.Column(db.Numeric(10, 2))
    dislike_colors = db.Column(JSONB, default=list)  # JSONB column: in Python it's a list
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Recommendation request log (unique req_id)
class RecommendationRequest(db.Model):
    __tablename__ = "recommendation_requests"
    id = db.Column(db.Integer, primary_key=True)
    req_id = db.Column(db.String(36), unique=True, index=True)
    user_id = db.Column(db.String(36), index=True, nullable=False)
    mode = db.Column(db.String(16), nullable=False)  # daily/travel/blogger
    context = db.Column(JSONB, default=dict)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    latency_ms = db.Column(db.Float)

# Recommendation results (FK to requests for easier management)
class RecommendationResult(db.Model):
    __tablename__ = "recommendation_results"
    id = db.Column(db.Integer, primary_key=True)
    req_id = db.Column(
        db.String(36),
        db.ForeignKey("recommendation_requests.req_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    rank = db.Column(db.Integer, nullable=False)
    score = db.Column(db.Float, nullable=False)
    outfit = db.Column(JSONB, nullable=False)  # {items:[...], price: ...}
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Weather cache (unique key: location:date)
class WeatherProfile(db.Model):
    __tablename__ = "weather_profiles"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(128), unique=True, index=True)     # f"{location}:{date}"
    payload = db.Column(JSONB, nullable=False)                   # {temp_min,temp_max,rain_prob,wind}
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# User's selected outfit (core for similar-context pinning)
class OutfitSelection(db.Model):
    __tablename__ = "outfit_selections"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String, index=True, nullable=False)
    mode = db.Column(db.String, nullable=False)      # 'daily'/'blogger'/'travel'
    items = db.Column(db.JSON, nullable=False)       # [{sku,name,category,color,price}, ...]
    price = db.Column(db.Numeric(10, 2))
    ctx_bucket = db.Column(db.String, index=True, nullable=False)  # bucket key for similar context
    ctx_snapshot = db.Column(db.JSON)                # optional: snapshot of ctx/weather when selected
    created_at = db.Column(db.DateTime, server_default=func.now())

    __table_args__ = (
        # Frequently used by engine: latest record by (user, mode, bucket)
        db.Index(
            "ix_outfit_sel_user_mode_bucket_created",
            "user_id", "mode", "ctx_bucket", "created_at"
        ),
    )
