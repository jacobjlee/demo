from app.models.blogger_user import BloggerUser
from app.extensions import db

def test_blogger_user_crud(test_app):
    user = BloggerUser(
        email="blogger@test.com",
        display_name="FashionBlogger",
        preferred_dress_codes=["casual", "streetwear"],
        allowed_exclusions=["leather"],
        clean_only_default=True,
    )
    user.set_password("secure123")
    db.session.add(user)
    db.session.commit()

    assert user.check_password("secure123")
    assert user.preferred_dress_codes == ["casual", "streetwear"]

    user.add_preferred_dress_code("formal")
    assert "formal" in user.preferred_dress_codes

    user.add_exclusion("fur")
    assert "fur" in user.allowed_exclusions

    user.share_outfit(outfit_id="O123")
    assert user.total_outfits_shared == 1