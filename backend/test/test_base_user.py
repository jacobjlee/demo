def test_base_user_crud(test_app):
    from app.models.base_user import BaseUser, AccountStatus
    from app.extensions import db

    # Create user
    user = BaseUser(email="demo@test.com", display_name="DemoUser")
    user.set_password("123456")
    db.session.add(user)
    db.session.commit()

    assert user.check_password("123456")
    assert not user.check_password("wrong")

    # Update info
    user.update_contact(new_email="updated@test.com", new_display_name="UpdatedDemo")
    user.update_locale("zh_CN")
    user.update_timezone("Australia/Sydney")
    assert user.locale == "zh_CN"
    assert user.timezone == "Australia/Sydney"

    # Status change
    user.activate()
    assert user.status == AccountStatus.ACTIVE
    user.deactivate()
    assert user.status == AccountStatus.INACTIVE

    # Last login
    user.touch_last_login()
    assert user.last_login_at is not None

