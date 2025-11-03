from datetime import datetime, timedelta
from app.models.retailer_user import RetailerUser
from app.extensions import db

def test_subscription_status_and_upgrade(test_app):
    user = RetailerUser(
        email="shop@test.com",
        display_name="ShopOwner",
        retailer_id="R123",
        shop_name="Sunny Boutique",
        subscription_tier="basic",
    )
    user.set_password("abc123")
    db.session.add(user)
    db.session.commit()

    assert user.is_subscription_active() is True
    assert user.subscription_tier == "basic"

    user.upgrade_subscription("premium", duration_months=2)
    assert user.subscription_tier == "premium"
    assert user.subscription_expires_at is not None
    assert user.subscription_expires_at > datetime.utcnow()

    old_expire = user.subscription_expires_at
    user.upgrade_subscription("premium", duration_months=1)
    assert user.subscription_expires_at > old_expire


def test_to_dict_output(test_app):
    """Test to_dict returns correct structure"""
    user = RetailerUser(
        email="retailer@test.com",
        display_name="Fashion Retailer",
        retailer_id="R555",
        shop_name="Test Shop",
        business_type="boutique",
        product_categories=["menswear", "accessories"],
        total_products=100,
        active_products=80,
    )
    user.set_password("abc123")
    db.session.add(user)
    db.session.commit()

    user_dict = user.to_dict()
    assert "retailer_id" in user_dict
    assert user_dict["shop_name"] == "Test Shop"
    assert user_dict["total_products"] == 100
