import uuid
from app.models.base_user import BaseUser, AccountStatus
from app.models.blogger_user import BloggerUser
from app.models.retailer_user import RetailerUser
from app.models.tech_user import TechUser
from app.extensions import db


def create_base_user(email, password, display_name, locale='en_US', timezone='UTC'):
    """Create a basic user account"""
    # Check if user already exists
    if BaseUser.query.filter_by(email=email).first():
        return None
    
    user = BaseUser(
        email=email,
        display_name=display_name,
        locale=locale,
        timezone=timezone,
        status=AccountStatus.PENDING
    )
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    return user

def create_blogger_user(email, password, display_name, preferred_dress_codes=None, 
                        allowed_exclusions=None, clean_only_default=False):
    """Create a blogger user account"""
    # Check if user already exists
    if BaseUser.query.filter_by(email=email).first():
        return None
    
    user = BloggerUser(
        email=email,
        display_name=display_name,
        preferred_dress_codes=preferred_dress_codes or [],
        allowed_exclusions=allowed_exclusions or [],
        clean_only_default=clean_only_default,
        status=AccountStatus.PENDING
    )
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    return user

def create_retailer_user(email, password, display_name, shop_name, 
                        retailer_id=None, business_type=None, 
                        product_categories=None, subscription_tier='basic'):
    """Create a retailer user account"""
    # Check if user already exists
    if BaseUser.query.filter_by(email=email).first():
        return None
    
    # Generate retailer_id if not provided
    if not retailer_id:
        retailer_id = f"RET-{str(uuid.uuid4())[:8].upper()}"
    
    # Check if retailer_id already exists
    if RetailerUser.query.filter_by(retailer_id=retailer_id).first():
        return None
    
    user = RetailerUser(
        email=email,
        display_name=display_name,
        shop_name=shop_name,
        retailer_id=retailer_id,
        business_type=business_type,
        product_categories=product_categories or [],
        subscription_tier=subscription_tier,
        status=AccountStatus.PENDING
    )
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    return user

def create_tech_user(email, password, display_name, locale='en_US', timezone='UTC'):
    """Create a tech user account (polymorphic 'tech')"""
    if BaseUser.query.filter_by(email=email).first():
        return None
    user = TechUser(
        email=email,
        display_name=display_name,
        locale=locale,
        timezone=timezone,
        status=AccountStatus.PENDING
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


def authenticate_user(email, password):
    """Authenticate a user by email and password"""
    user = BaseUser.query.filter_by(email=email).first()
    
    if user and user.check_password(password):
        # Update last login
        user.touch_last_login()
        return user
    
    return None

def get_user_by_id(user_id):
    """Get user by user_id"""
    return BaseUser.query.filter_by(user_id=user_id).first()

def get_user_by_email(email):
    """Get user by email"""
    return BaseUser.query.filter_by(email=email).first()

def get_blogger_by_id(user_id):
    """Get blogger user by user_id"""
    return BloggerUser.query.filter_by(user_id=user_id).first()

def get_retailer_by_id(user_id):
    """Get retailer user by user_id"""
    return RetailerUser.query.filter_by(user_id=user_id).first()

def get_retailer_by_retailer_id(retailer_id):
    """Get retailer user by retailer_id"""
    return RetailerUser.query.filter_by(retailer_id=retailer_id).first()

def activate_user(user_id):
    """Activate a user account"""
    user = get_user_by_id(user_id)
    if user:
        user.activate()
        return True
    return False

def deactivate_user(user_id):
    """Deactivate a user account"""
    user = get_user_by_id(user_id)
    if user:
        user.deactivate()
        return True
    return False

def update_user_profile(user_id, email=None, display_name=None, locale=None, timezone=None):
    """Update user profile information"""
    user = get_user_by_id(user_id)
    if not user:
        return None
    
    if email or display_name:
        user.update_contact(new_email=email, new_display_name=display_name)
    if locale:
        user.update_locale(locale)
    if timezone:
        user.update_timezone(timezone)
    
    return user

def delete_user(user_id):
    """Delete a user account (soft delete by deactivating)"""
    user = get_user_by_id(user_id)
    if user:
        user.status = AccountStatus.INACTIVE
        db.session.commit()
        return True
    return False
