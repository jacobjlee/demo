# app/services/reco/agents/generation.py
import random
from typing import List
from app.models.catalog import CatalogItem
from .types import RecoContext, CandidateItem, CandidateOutfit
from app.services.ai.client import llm, LLMError

def _ci_dict(x: CatalogItem) -> dict:
    return dict(
        sku=x.sku,
        name=x.name,
        category=x.category or "",
        color=x.color,
        price=float(x.price or 0),
    )

def _to_candidate(out) -> CandidateOutfit:
    items = [
        CandidateItem(
            sku=i.get("sku"),
            name=i["name"],
            category=i["category"],
            color=i.get("color"),
            price=float(i["price"]),
        )
        for i in out["items"]
    ]
    return CandidateOutfit(items=items, price=float(out["price"]))

class OutfitGenerationAgent:
    def _sample_inventory(self) -> dict:
        print("[GENERATION] _sample_inventory: Querying database for catalog items...")
        
        q = lambda like: CatalogItem.query.filter(
            CatalogItem.category.ilike(like),
            CatalogItem.stock > 0
        ).limit(100)

        print("[GENERATION] Querying tops...")
        tops    = [_ci_dict(x) for x in q("%top%")]
        print(f"[GENERATION] Found {len(tops)} tops")
        
        print("[GENERATION] Querying bottoms...")
        bottoms = [_ci_dict(x) for x in q("%pant%")]
        print(f"[GENERATION] Found {len(bottoms)} bottoms")
        
        print("[GENERATION] Querying shoes...")
        shoes   = [_ci_dict(x) for x in q("%shoe%")]
        print(f"[GENERATION] Found {len(shoes)} shoes")
        
        print("[GENERATION] Querying outers...")
        outers  = [_ci_dict(x) for x in CatalogItem.query.filter(
            (CatalogItem.category.ilike("%coat%"))
            | (CatalogItem.name.ilike("%jacket%"))
            | (CatalogItem.name.ilike("%hoodie%")),
            CatalogItem.stock > 0
        ).limit(100)]
        print(f"[GENERATION] Found {len(outers)} outers")

        rnd = random.sample
        result = {
            "tops":    rnd(tops,    min(8, len(tops)))    if tops    else [],
            "bottoms": rnd(bottoms, min(8, len(bottoms))) if bottoms else [],
            "shoes":   rnd(shoes,   min(6, len(shoes)))   if shoes   else [],
            "outers":  rnd(outers,  min(4, len(outers)))  if outers  else [],
        }
        
        print(f"[GENERATION] Sampled inventory: tops={len(result['tops'])}, bottoms={len(result['bottoms'])}, shoes={len(result['shoes'])}, outers={len(result['outers'])}")
        return result

    def _ai_generate(self, ctx: RecoContext, k: int, inv: dict) -> List[CandidateOutfit]:
        system = "You are a fashion recommender. Always return STRICT JSON with outfits referencing given SKUs."
        user = f"""
Context:
- mode: {ctx.mode}
- location/date: {ctx.location} / {ctx.date}
- activities: {ctx.activities}
- budget: {ctx.budget}
{f'- user preferences: {ctx.user_preferences}' if ctx.user_preferences else ''}

Inventory samples (use only these items; reference by sku):
tops={inv['tops']}
bottoms={inv['bottoms']}
shoes={inv['shoes']}
outers={inv['outers']}

Task:
Return {k} diverse outfits. Each outfit MUST be:
- items: list of 2-4 objects chosen from tops/bottoms/shoes/outers (at least one top and one bottom)
- price: sum of item prices
- Prefer staying within budget if budget is provided.
- If weather is cold (temp_min < 15) prefer adding an outer if available.
{f'- Consider user preferences: {ctx.user_preferences}' if ctx.user_preferences else ''}
"""
        schema = """{
  "outfits":[
    {"items":[{"sku":"T001","name":"...","category":"top","color":"white","price":19.9}], "price": 120.0}
  ]
}"""
        data = llm.json_chat(system, user, schema)
        return [_to_candidate(o) for o in data.get("outfits", [])]

    def _fallback_generate(self, k: int, inv: dict) -> List[CandidateOutfit]:
        combos, seen = [], set()

        def add(items):
            price = sum(i["price"] for i in items)
            key = tuple(sorted((i["name"], i["category"]) for i in items))
            if key in seen:
                return
            seen.add(key)
            combos.append(
                CandidateOutfit(
                    items=[
                        CandidateItem(
                            sku=i.get("sku"),
                            name=i["name"],
                            category=i["category"],
                            color=i.get("color"),
                            price=float(i["price"]),
                        )
                        for i in items
                    ],
                    price=price,
                )
            )

        tops, bottoms, shoes, outers = inv["tops"], inv["bottoms"], inv["shoes"], inv["outers"]
        if not tops or not bottoms:
            return []

        for t in tops:
            for b in bottoms:
                # Basic combo (no shoes/outer)
                add([t, b])
                # With shoes
                for s in shoes[:3]:
                    add([t, b, s])
                # With outerwear
                for o in outers[:2]:
                    add([t, b, o])
                # With both shoes and outerwear (few)
                for s in shoes[:2]:
                    for o in outers[:1]:
                        add([t, b, s, o])

        random.shuffle(combos)
        return combos[:k]

    def generate(self, user_id: str, ctx: RecoContext, k: int = 50) -> List[CandidateOutfit]:
        print("[GENERATION] ========== Starting outfit generation ==========")
        print(f"[GENERATION] user_id={user_id}, k={k}")
        
        inv = self._sample_inventory()
        print(f"[GENERATION] Inventory: tops={len(inv.get('tops', []))}, bottoms={len(inv.get('bottoms', []))}, shoes={len(inv.get('shoes', []))}")
        
        if not inv["tops"] or not inv["bottoms"]:
            print("[GENERATION] ❌ ERROR: No tops or bottoms in inventory! Returning empty list.")
            print(f"[GENERATION]   inv['tops']: {inv.get('tops', [])}")
            print(f"[GENERATION]   inv['bottoms']: {inv.get('bottoms', [])}")
            return []
        
        try:
            print(f"[GENERATION] Calling _ai_generate...")
            outs = self._ai_generate(ctx, k, inv)
            print(f"[GENERATION] _ai_generate returned {len(outs) if outs else 0} outfits")
            if outs:
                result = outs[:k]
                print(f"[GENERATION] ✅ Returning {len(result)} outfits")
                return result
            else:
                print("[GENERATION] ⚠️ _ai_generate returned empty list")
        except LLMError:
            pass
        return self._fallback_generate(k, inv)
