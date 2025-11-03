import uuid
from datetime import datetime, timezone
from enum import Enum

from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db

class AccountStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING = "pending"

class BaseUser(db.Model):
    __tablename__ = 'base_users'
    
    # Primary identification
    user_id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(200), nullable=False)
    
    # Profile information
    display_name = db.Column(db.String(100), nullable=False)
    status = db.Column(db.Enum(AccountStatus), default=AccountStatus.PENDING, nullable=False)
    locale = db.Column(db.String(10), default='en_US')
    timezone = db.Column(db.String(50), default='UTC')
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime)
    
    # User type discrimination
    user_type = db.Column(db.String(50))
    
    __mapper_args__ = {
        'polymorphic_identity': 'base_user',
        'polymorphic_on': user_type
    }
    
    def set_password(self, password):
        """Hash and set the user password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify password against hash"""
        return check_password_hash(self.password_hash, password)
    
    def update_contact(self, new_email=None, new_display_name=None):
        """Update contact information"""
        if new_email:
            self.email = new_email
        if new_display_name:
            self.display_name = new_display_name
        db.session.commit()
    
    def update_locale(self, new_locale):
        """Update user locale"""
        self.locale = new_locale
        db.session.commit()
    
    def update_timezone(self, new_tz):
        """Update user timezone"""
        self.timezone = new_tz
        db.session.commit()
    
    def touch_last_login(self):
        """Update last login timestamp to current time"""
        self.last_login_at = datetime.now(timezone.utc)
        db.session.commit()
    
    def activate(self):
        """Activate the user account"""
        self.status = AccountStatus.ACTIVE
        db.session.commit()
    
    def deactivate(self):
        """Deactivate the user account"""
        self.status = AccountStatus.INACTIVE
        db.session.commit()
    
    def to_dict(self):
        """Convert user object to dictionary"""
        if self.user_type == "retailer":
            role = "retailer"
        elif self.user_type == "tech":
            role = "tech"
        else:
            role = "user"
        return {
            "user_id": self.user_id,
            "email": self.email,
            "display_name": self.display_name,
            "status": self.status.value if isinstance(self.status, AccountStatus) else self.status,
            "locale": self.locale,
            "timezone": self.timezone,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "user_type": self.user_type,
            "role": role,
        }
