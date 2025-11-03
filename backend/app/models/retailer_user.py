from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy import JSON

from app.models.base_user import BaseUser
from app.extensions import db

class UploadResult(Enum):
    SUCCESS = "success"
    PENDING = "pending"
    FAILED = "failed"
    PROCESSING = "processing"

class RetailerUser(BaseUser):
    __tablename__ = 'retailer_users'
    
    # Foreign key to base user
    user_id = db.Column(db.String(36), db.ForeignKey('base_users.user_id'), primary_key=True)
    
    # Retailer-specific attributes
    retailer_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    shop_name = db.Column(db.String(200), nullable=False)
    
    # Business information
    business_type = db.Column(db.String(50))  # e.g., "boutique", "department_store", "online"
    product_categories = db.Column(JSON, default=list)  # e.g., ["menswear", "womenswear", "accessories"]
    
    # Catalog management
    total_products = db.Column(db.Integer, default=0)
    active_products = db.Column(db.Integer, default=0)
    last_catalog_update = db.Column(db.DateTime)
    
    # Performance metrics
    total_outfit_views = db.Column(db.Integer, default=0)
    total_product_clicks = db.Column(db.Integer, default=0)
    conversion_rate = db.Column(db.Float, default=0.0)
    
    # Subscription tier (if applicable)
    subscription_tier = db.Column(db.String(20), default="basic")  # basic, premium, enterprise
    subscription_expires_at = db.Column(db.DateTime)
    
    __mapper_args__ = {
        'polymorphic_identity': 'retailer',
    }
    
    def upload_catalog(self, file_ref):
        """
        Upload a product catalog file
        Args:
            file_ref: reference to uploaded file (CSV, JSON, etc.)
        Returns:
            UploadResult enum
        """
        from app.services.catalog_service import process_catalog_upload
        
        try:
            result = process_catalog_upload(retailer=self, file_ref=file_ref)
            
            if result['status'] == 'success':
                self.total_products = result.get('total_products', self.total_products)
                self.active_products = result.get('active_products', self.active_products)
                self.last_catalog_update = datetime.utcnow()
                db.session.commit()
                return UploadResult.SUCCESS
            elif result['status'] == 'processing':
                return UploadResult.PROCESSING
            else:
                return UploadResult.FAILED
                
        except Exception as e:
            print(f"Catalog upload error: {str(e)}")
            return UploadResult.FAILED
    
    def view_performance(self, date_range):
        """
        View performance metrics for a given date range
        Args:
            date_range: tuple of (start_date, end_date)
        Returns:
            PerformanceReport dictionary
        """
        from app.services.analytics_service import generate_retailer_report
        
        start_date, end_date = date_range
        
        report = generate_retailer_report(
            retailer_id=self.retailer_id,
            start_date=start_date,
            end_date=end_date
        )
        
        return {
            "retailer_id": self.retailer_id,
            "shop_name": self.shop_name,
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "metrics": {
                "outfit_views": report.get('outfit_views', 0),
                "product_clicks": report.get('product_clicks', 0),
                "conversion_rate": report.get('conversion_rate', 0.0),
                "top_products": report.get('top_products', []),
                "revenue": report.get('revenue', 0.0)
            },
            "comparison": report.get('comparison', {}),
            "recommendations": report.get('recommendations', [])
        }
    
    def update_product_status(self, product_id, is_active):
        """Update the active status of a product"""
        from app.models.product import Product
        
        product = Product.query.filter_by(
            id=product_id, 
            retailer_id=self.retailer_id
        ).first()
        
        if product:
            product.is_active = is_active
            if is_active:
                self.active_products += 1
            else:
                self.active_products = max(0, self.active_products - 1)
            db.session.commit()
            return True
        return False
    
    def is_subscription_active(self):
        """Check if subscription is still active"""
        if not self.subscription_expires_at:
            return self.subscription_tier == "basic"
        return datetime.utcnow() < self.subscription_expires_at
    
    def upgrade_subscription(self, new_tier, duration_months=1):
        """Upgrade subscription tier"""
        self.subscription_tier = new_tier
        if self.subscription_expires_at and self.subscription_expires_at > datetime.utcnow():
            self.subscription_expires_at += timedelta(days=30 * duration_months)
        else:
            self.subscription_expires_at = datetime.utcnow() + timedelta(days=30 * duration_months)
        db.session.commit()
    
    def to_dict(self):
        """Convert retailer user to dictionary"""
        base_dict = super().to_dict()
        base_dict.update({
            "retailer_id": self.retailer_id,
            "shop_name": self.shop_name,
            "business_type": self.business_type,
            "product_categories": self.product_categories,
            "total_products": self.total_products,
            "active_products": self.active_products,
            "last_catalog_update": self.last_catalog_update.isoformat() if self.last_catalog_update else None,
            "total_outfit_views": self.total_outfit_views,
            "total_product_clicks": self.total_product_clicks,
            "conversion_rate": self.conversion_rate,
            "subscription_tier": self.subscription_tier,
            "subscription_expires_at": self.subscription_expires_at.isoformat() if self.subscription_expires_at else None,
            "subscription_active": self.is_subscription_active()
        })
        return base_dict
