from typing import Any, Dict, Optional
from app.services.profile_service import ProfileService
from app.services.wardrobe_service import WardrobeService

try:
    from app.models import User
except Exception:
    User = None

def _user_public(u) -> Dict[str, Any]:
    if not u:
        return {"id": None}
    return {
        "id": getattr(u, "id", None),
        "name": getattr(u, "name", None) or getattr(u, "username", None),
        "email": getattr(u, "email", None),
        "role": getattr(u, "role", None),
        "createdAt": getattr(u, "created_at", None).isoformat() if getattr(u, "created_at", None) else None,
    }

class UserPlatformService:
    @staticmethod
    def get_me(user_id: int, clean_only: bool=False, limit: Optional[int]=None) -> Dict[str, Any]:
        user_obj = User.query.get(user_id) if User is not None else None
        profile  = ProfileService.getProfile(user_id)
        items    = WardrobeService.listItems(user_id, clean_only)
        if limit is not None:
            items = items[: int(limit)]
        wardrobe = [i.to_dict() if hasattr(i, "to_dict") else {
            "id": i.id,
            "name": getattr(i, "name", None),
            "category": getattr(i, "category", None),
            "color": getattr(i, "color", None),
            "material": getattr(i, "material", None),
            "size": getattr(i, "size", None),
            "is_clean": getattr(i, "is_clean", None),
        } for i in items]
        return {"user": _user_public(user_obj), "profile": profile, "wardrobe": wardrobe}