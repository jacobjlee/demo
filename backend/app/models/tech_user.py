from app.models.base_user import BaseUser
class TechUser(BaseUser):
    __mapper_args__ = {
        "polymorphic_identity": "tech", 
    }