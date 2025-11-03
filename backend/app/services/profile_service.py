from typing import Any, Dict, Optional, List
from app.extensions import db
from ..models import StyleProfile

def _to_list(val) -> List[str]:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    return [s.strip() for s in str(val).replace(",", ",").split(",") if s.strip()]

def _to_float_or_none(v):
    if v is None or v == "":
        return None
    return float(v)

class ProfileService:
    @staticmethod
    def getProfile(userId: int) -> Dict[str, Any]:
        sp: Optional[StyleProfile] = StyleProfile.query.filter_by(user_id=userId).first()
        if not sp:
            return {
                "style": None,
                "prefColors": [],
                "avoidColors": [],
                "budgetMin": None,
                "budgetMax": None,
                "topSize": None,
                "bottomSize": None,
            }
        return sp.to_dict()
    
    @staticmethod
    def updatePreferences(userId: int, prefs: Dict[str, Any]) -> None:
        sp: Optional[StyleProfile] = StyleProfile.query.filter_by(user_id=userId).first()
        if not sp:
            sp = StyleProfile(user_id=userId)
            db.session.add(sp)

        if "style" in prefs:
            sp.style = prefs.get("style")

        if "prefColors" in prefs:
            sp.pref_colors = _to_list(prefs.get("prefColors"))

        if "avoidColors" in prefs:
            sp.avoid_colors = _to_list(prefs.get("avoidColors"))

        if "budgetMin" in prefs:
            sp.budget_min = _to_float_or_none(prefs.get("budgetMin"))

        if "budgetMax" in prefs:
            sp.budget_max = _to_float_or_none(prefs.get("budgetMax"))

        if "topSize" in prefs:
            sp.top_size = prefs.get("topSize")

        if "bottomSize" in prefs:
            sp.bottom_size = prefs.get("bottomSize")

        if sp.budget_min is not None and sp.budget_min < 0:
            raise ValueError("budgetMin must be >= 0")
        if sp.budget_max is not None and sp.budget_max < 0:
            raise ValueError("budgetMax must be >= 0")
        if (sp.budget_min is not None and sp.budget_max is not None
                and sp.budget_min > sp.budget_max):
            raise ValueError("budgetMin must be <= budgetMax")

        db.session.commit()
    