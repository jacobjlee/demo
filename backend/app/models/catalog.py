# backend/app/models/catalog.py
from datetime import datetime, timezone
from enum import Enum
from app.extensions import db

class BatchStatus(str, Enum):
    PENDING = "pending"
    VALIDATED = "validated"
    FAILED = "failed"
    PUBLISHED = "published"

class ResultStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"

class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"

class CatalogItem(db.Model):
    __tablename__ = "catalog_items"
    id = db.Column(db.Integer, primary_key=True)
    retailer_id = db.Column(db.String(36), index=True, nullable=False)  # link to RetailerUser.user_id
    sku = db.Column(db.String(64), nullable=False, unique=True, index=True)
    name = db.Column(db.String(255), nullable=False)
    brand = db.Column(db.String(120))
    category = db.Column(db.String(120))
    color = db.Column(db.String(64))
    size = db.Column(db.String(64))
    price = db.Column(db.Numeric(10,2), nullable=False, default=0)
    stock = db.Column(db.Integer, nullable=False, default=0)
    image_url = db.Column(db.Text)
    status = db.Column(db.String(32), default="active")
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id, "retailer_id": self.retailer_id, "sku": self.sku,
            "name": self.name, "brand": self.brand, "category": self.category,
            "color": self.color, "size": self.size, "price": float(self.price or 0),
            "stock": self.stock, "image_url": self.image_url, "status": self.status,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

class UploadBatch(db.Model):
    __tablename__ = "upload_batches"
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.String(36), unique=True, index=True)  # can be a uuid4 string
    retailer_id = db.Column(db.String(36), index=True, nullable=False)
    file_name = db.Column(db.String(255))
    file_type = db.Column(db.String(32))  # csv/json
    status = db.Column(db.Enum(BatchStatus), nullable=False, default=BatchStatus.PENDING)
    uploaded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    notes = db.Column(db.Text)

class ValidationIssue(db.Model):
    __tablename__ = "validation_issues"
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.String(36), index=True, nullable=False)
    severity = db.Column(db.Enum(Severity), nullable=False)
    code = db.Column(db.String(64), nullable=False)
    message = db.Column(db.Text)
    row_no = db.Column(db.Integer)
    field = db.Column(db.String(64))

class UpdateResult(db.Model):
    __tablename__ = "update_results"
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.String(36), index=True, nullable=False)
    status = db.Column(db.Enum(ResultStatus), nullable=False)
    success_count = db.Column(db.Integer, default=0)
    error_count = db.Column(db.Integer, default=0)
    started_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    finished_at = db.Column(db.DateTime)
    exec_ms = db.Column(db.Float)

class PriceStockUpdate(db.Model):
    __tablename__ = "price_stock_updates"
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.String(36), index=True)
    sku = db.Column(db.String(64), index=True, nullable=False)
    new_price = db.Column(db.Numeric(10,2))
    new_stock = db.Column(db.Integer)
    status = db.Column(db.String(16), default="applied")  # applied/failed
    error = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Alert(db.Model):
    __tablename__ = "alerts"
    id = db.Column(db.Integer, primary_key=True)
    source = db.Column(db.String(64))
    severity = db.Column(db.String(16))
    message = db.Column(db.Text, nullable=False)
    details = db.Column("metadata", db.JSON)   
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    acknowledged_at = db.Column(db.DateTime)
