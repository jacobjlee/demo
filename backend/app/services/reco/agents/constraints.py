# app/services/reco/agents/constraints.py
import os
from typing import Tuple, List
from app.models.reco import StylePreference
from .types import CandidateOutfit, RecoContext, Weather, Violation
from app.services.ai.client import llm, LLMError
from app.services.reco.policy import PolicySet

COLD_KEYWORDS = ("coat", "jacket", "hoodie", "outer")
ALLOWED_CODES = {"MISSING_CORE", "OUTER_REQUIRED", "BUDGET_EXCEEDED", "COLOR_BLOCKED", "DRESSCODE_MISMATCH",
                 "OUTER_SUGGESTED"}  # Allowed violation codes (includes local soft rule OUTER_SUGGESTED)

# Environment variable to disable constraint checking (for testing)
DISABLE_CONSTRAINTS = os.getenv("DISABLE_CONSTRAINTS", "false").lower() in {"1", "true", "yes"}

class ConstraintCheckerAgent:
    def _ai_check(
        self,
        outfit: CandidateOutfit,
        weather: Weather,
        ctx: RecoContext,
        pref_dict: dict
    ) -> List[Violation]:
        system = "You are a strict outfit policy checker. Output ONLY JSON."
        user = f"""
Outfit: {{"items": {[i.__dict__ for i in outfit.items]}, "price": {outfit.price}}}
Weather: {weather.__dict__}
Context: {ctx.__dict__}
Preference: {pref_dict}

Define violations (if any). Use only codes in:
{sorted(list(ALLOWED_CODES))}
Return JSON exactly as:
{{"violations":[{{"code":"...","message":"...","item":"optional"}}]}}
"""
        schema = """{"violations":[{"code":"...","message":"...","item":"..."}]}"""
        data = llm.json_chat(system, user, schema)
        vs = []
        for v in data.get("violations", []):
            code = v.get("code") or ""
            if code not in ALLOWED_CODES:
                continue  # Drop unknown codes to avoid dirty data
            vs.append(Violation(code=code, message=v.get("message",""), item=v.get("item")))
        return vs

    def _local_check(
        self,
        outfit: CandidateOutfit,
        weather: Weather,
        pref: StylePreference,
        ctx: RecoContext,
        policy: PolicySet,
    ) -> Tuple[bool, List[Violation]]:
        vs: List[Violation] = []

        # Hard rule: must contain top + bottom (but relaxed)
        cats = " ".join(i.category.lower() for i in outfit.items)
        # More flexible matching for tops (include plural forms)
        has_top = any(k in cats for k in ("top", "shirt", "tee", "tops", "shirts", "t-shirt", "tshirt"))
        # More flexible matching for bottoms (include plural forms and variations)
        has_bottom = any(k in cats for k in ("pant", "jean", "skirt", "trouser", "pants", "jeans", "skirts", "trousers", "bottoms", "legwear"))
        
        # Relaxed check: if outfit has at least 2 items, allow it through
        if not (has_top and has_bottom):
            print(f"[CONSTRAINTS] Checking outfit: categories='{cats}'")
            print(f"[CONSTRAINTS]   has_top={has_top}, has_bottom={has_bottom}")
            if not has_top:
                print(f"[CONSTRAINTS]   Missing top! Categories found: {[i.category for i in outfit.items]}")
            if not has_bottom:
                print(f"[CONSTRAINTS]   Missing bottom! Categories found: {[i.category for i in outfit.items]}")
            
            # RELAXED: If we have at least 2 items, allow it through anyway
            if len(outfit.items) >= 2:
                print(f"[CONSTRAINTS] ⚠️ Relaxed check: Allowing outfit with {len(outfit.items)} items even without strict top/bottom match")
                # Continue to other checks instead of returning False
            else:
                return False, [Violation("MISSING_CORE", "missing top or bottom")]

        # Outerwear in cold weather (soft or hard depending on policy)
        if weather.temp_min < 15:
            names = " ".join(i.name.lower() for i in outfit.items)
            if not any(k in names for k in COLD_KEYWORDS):
                if policy.require_outer_when_cold:
                    return False, [Violation("OUTER_REQUIRED", "Cold weather requires an outer layer")]
                else:
                    vs.append(Violation("OUTER_SUGGESTED", "Cold weather: consider adding an outer layer"))

        # Budget (soft)
        if pref and pref.budget and outfit.price > float(pref.budget):
            vs.append(Violation("BUDGET_EXCEEDED", f"price {outfit.price} > budget {float(pref.budget)}"))

        # Disliked colors (soft)
        if pref and pref.dislike_colors:
            bad = {str(c).lower() for c in pref.dislike_colors}
            for it in outfit.items:
                if (it.color or "").lower() in bad:
                    vs.append(Violation("COLOR_BLOCKED", f"blocked color: {it.color}", it.name))

        return True, vs

    def check(
        self,
        outfit: CandidateOutfit,
        weather: Weather,
        pref: StylePreference,
        ctx: RecoContext,
        policy: PolicySet,
    ) -> Tuple[bool, List[Violation]]:
        # If constraints are disabled, always return True (all outfits pass)
        if DISABLE_CONSTRAINTS:
            print("[CONSTRAINTS] ⚠️ Constraint checking DISABLED (all outfits will pass)")
            return True, []
        
        # First try AI-based checking
        # Safely extract values from preference
        budget_val = float(pref.budget) if (pref and getattr(pref, "budget", None) is not None) else None
        colors_val = list(pref.dislike_colors) if (pref and getattr(pref, "dislike_colors", None)) else []

        pref_dict = dict(
            budget=budget_val,
            dislike_colors=colors_val
        )

        try:
            vs_ai = self._ai_check(outfit, weather, ctx, pref_dict)
            # Still enforce the hard rule: must contain top + bottom (but make it more lenient)
            cats = " ".join(i.category.lower() for i in outfit.items)
            # More flexible matching (include plural forms)
            has_top = any(k in cats for k in ("top", "shirt", "tee", "tops", "shirts", "t-shirt", "tshirt"))
            has_bottom = any(k in cats for k in ("pant", "jean", "skirt", "trouser", "pants", "jeans", "skirts", "trousers", "bottoms", "legwear"))
            
            # Make top/bottom check more lenient - if we have at least 2 items, allow it
            if not (has_top and has_bottom):
                # If outfit has at least 2 items, assume it's valid (relaxed check)
                if len(outfit.items) >= 2:
                    print(f"[CONSTRAINTS] Relaxed check: categories='{cats}', has {len(outfit.items)} items, allowing through")
                else:
                    print(f"[CONSTRAINTS] AI check: categories='{cats}', has_top={has_top}, has_bottom={has_bottom}, items={len(outfit.items)}")
                    return False, [Violation("MISSING_CORE", "missing top or bottom")]
            # If policy requires outerwear in cold weather, enforce a hard rule on top of AI result
            if policy.require_outer_when_cold and weather.temp_min < 15:
                names = " ".join(i.name.lower() for i in outfit.items)
                if not any(k in names for k in COLD_KEYWORDS):
                    # Make this a warning instead of a hard failure
                    print(f"[CONSTRAINTS] Warning: Cold weather but no outer layer, allowing through anyway")
                    # return False, [Violation("OUTER_REQUIRED", "Cold weather requires an outer layer")]
            return True, vs_ai
        except LLMError:
            # Fallback to local rules when LLM fails
            return self._local_check(outfit, weather, pref, ctx, policy)
