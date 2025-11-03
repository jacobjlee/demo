from datetime import datetime

from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy import JSON
from sqlalchemy.ext.mutable import MutableList
from app.models.base_user import BaseUser
from app.extensions import db

class BloggerUser(BaseUser):
    __tablename__ = 'blogger_users'
    
    # Foreign key to base user
    user_id = db.Column(db.String(36), db.ForeignKey('base_users.user_id'), primary_key=True)
    
    # Blogger-specific attributes
    blogger_since = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    # preferred_dress_codes = db.Column(JSON, default=list)  # e.g., ["casual", "business", "formal"]
    # allowed_exclusions = db.Column(JSON, default=list)  # e.g., ["leather", "fur", "wool"]
    # Using MutableList.as_mutable(JSON) instead of plain JSON to track in-place mutations of JSON fields.
    preferred_dress_codes = db.Column(MutableList.as_mutable(JSON), default=list)
    allowed_exclusions = db.Column(MutableList.as_mutable(JSON), default=list)
    clean_only_default = db.Column(db.Boolean, default=False)
    
    # Stats
    total_outfits_generated = db.Column(db.Integer, default=0)
    total_outfits_shared = db.Column(db.Integer, default=0)
    follower_count = db.Column(db.Integer, default=0)
    
    __mapper_args__ = {
        'polymorphic_identity': 'blogger',
    }
    
    def request_blogger_outfit(self, constraints):
        """
        Request an outfit generation with specific constraints
        Args:
            constraints: dict with keys like dress_code, occasion, colors, exclusions, etc.
        Returns:
            OutfitSet object (to be implemented)
        """
        # This would interface with your AI outfit generation service
        # For now, return a placeholder
        from app.services.outfit_service import generate_outfit
        
        outfit = generate_outfit(
            user=self,
            dress_codes=constraints.get('dress_codes', self.preferred_dress_codes),
            exclusions=constraints.get('exclusions', self.allowed_exclusions),
            clean_only=constraints.get('clean_only', self.clean_only_default),
            **constraints
        )
        
        self.total_outfits_generated += 1
        db.session.commit()
        
        return outfit
    
    def lock_and_regenerate(self, parts_locked):
        """
        Lock certain parts of an outfit and regenerate the rest
        Args:
            parts_locked: list of outfit part IDs to keep locked
        Returns:
            Updated OutfitSet
        """
        from app.services.outfit_service import regenerate_outfit_parts
        
        outfit = regenerate_outfit_parts(user=self, locked_parts=parts_locked)
        self.total_outfits_generated += 1
        db.session.commit()
        
        return outfit
    
    def share_outfit(self, outfit_id):
        """Share an outfit to the blogger's platform"""
        # Implementation would post to social media, blog, etc.
        self.total_outfits_shared += 1
        db.session.commit()
        return True
    
    def add_preferred_dress_code(self, dress_code):
        """Add a preferred dress code"""
        if dress_code not in self.preferred_dress_codes:
            self.preferred_dress_codes.append(dress_code)
            db.session.commit()
    
    def add_exclusion(self, exclusion):
        """Add a material/item exclusion"""
        if exclusion not in self.allowed_exclusions:
            self.allowed_exclusions.append(exclusion)
            db.session.commit()
    
    def to_dict(self):
        """Convert blogger user to dictionary"""
        base_dict = super().to_dict()
        base_dict.update({
            "blogger_since": self.blogger_since.isoformat() if self.blogger_since else None,
            "preferred_dress_codes": self.preferred_dress_codes,
            "allowed_exclusions": self.allowed_exclusions,
            "clean_only_default": self.clean_only_default,
            "total_outfits_generated": self.total_outfits_generated,
            "total_outfits_shared": self.total_outfits_shared,
            "follower_count": self.follower_count
        })
        return base_dict
