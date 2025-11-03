import os
import pytest
from app import create_app
from app.extensions import db

@pytest.fixture(scope="function")
def test_app():
    app = create_app()
    # Persist to a local file DB by default so test data can be inspected via the running server
    db_uri = os.getenv("SQLALCHEMY_DATABASE_URI", "sqlite:///local.db")
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": db_uri,
    })
    keep_db = os.getenv("KEEP_TEST_DB", "true").lower() in {"1", "true", "yes"}
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        if not keep_db:
            db.drop_all()