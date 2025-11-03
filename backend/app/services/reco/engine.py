# app/services/reco/engine.py
import time, uuid, os
from typing import List, Union

from app.extensions import db
from app.models.reco import (
    RecommendationRequest, RecommendationResult,
    StylePreference, OutfitSelection
)

from app.services.reco.agents.types import RecoContext, CandidateOutfit, CandidateItem
from .agents.forecast import ForecastReasoningAgent
from .agents.generation import OutfitGenerationAgent
from .agents.constraints import ConstraintCheckerAgent
from .agents.packing import PackingOptimizerAgent
from app.services.reco.similarity import ctx_bucket
from app.services.reco.policy import get_policy_for_mode

# ---- agent singletons ----
_forecast = ForecastReasoningAgent()
_gen = OutfitGenerationAgent()
_ck = ConstraintCheckerAgent()
_pack = PackingOptimizerAgent()

def _uuid() -> str:
    return str(uuid.uuid4())

def _to_candidate_outfit_from_json(items, price) -> CandidateOutfit:
    return CandidateOutfit(
        items=[
            CandidateItem(
                sku=i.get("sku"),
                name=i["name"],
                category=i["category"],
                color=i.get("color"),
                price=float(i["price"]),
            ) for i in items
        ],
        price=float(price or 0),
    )

def _item_key(c: CandidateOutfit):
    return frozenset((getattr(x, "sku", None), x.name, x.category) for x in c.items)

def _same_items(a: CandidateOutfit, b: CandidateOutfit) -> bool:
    return _item_key(a) == _item_key(b)

def recommend(
    user_id: str,
    ctx: Union[RecoContext, dict, None],
    topn: int = 2
):
    """Main flow (legacy) or LangChain controller (when enabled via env):
    - generate -> constraints (with Policy) -> scoring (weights) -> similar-context pin -> packing list.
    Returns diagnostics aligned with results: includes score, violations, explanation.
    """
    # Feature flag: route to controller agent if enabled
    if os.getenv("AGENT_ENABLED", "false").lower() in {"1", "true", "yes"}:
        if ctx is None or isinstance(ctx, dict):
            ctx = RecoContext(**(ctx or {}))
        if not ctx.mode:
            ctx.mode = "daily"
        try:
            if os.getenv("AGENT_DEBUG", "false").lower() in {"1", "true", "yes"}:
                print("[ENGINE] Agent path enabled; delegating to controller")
            from app.services.reco.agents.langchain_agent import controller

            # Persist a request row so /recommendations/requests has entries even in Agent mode
            t0 = time.time()
            ctx_dict = {
                "location": ctx.location,
                "date": ctx.date,
                "activities": ctx.activities,
                "budget": ctx.budget,
                "duration_days": getattr(ctx, "duration_days", 1),
                "mode": ctx.mode,
            }
            req = RecommendationRequest(
                req_id=_uuid(),
                user_id=user_id or "anonymous",
                mode=ctx.mode,
                context=ctx_dict,
            )
            db.session.add(req)
            db.session.commit()

            # Run controller
            results, packing, weather, diagnostics = controller.recommend(user_id or "anonymous", ctx, topn)

            # Persist top-n results (align to diagnostics)
            for idx, c in enumerate(results, start=1):
                diag = diagnostics[idx - 1] if idx - 1 < len(diagnostics) else {"score": 0.0}
                db.session.add(RecommendationResult(
                    req_id=req.req_id,
                    rank=idx,
                    score=float(diag.get("score", 0.0)),
                    outfit={"items": [i.__dict__ for i in c.items], "price": float(c.price or 0.0)},
                ))
            req.latency_ms = (time.time() - t0) * 1000.0
            db.session.commit()
            return results, packing, weather, diagnostics
        except Exception:
            # Fall through to legacy pipeline on any agent error
            if os.getenv("AGENT_DEBUG", "false").lower() in {"1", "true", "yes"}:
                print("[ENGINE] Agent failed; falling back to legacy pipeline")
            pass
    print("[ENGINE] ========== Starting recommendation engine ==========")
    print(f"[ENGINE] user_id={user_id}, topn={topn}")
    
    # Normalize ctx
    if ctx is None or isinstance(ctx, dict):
        ctx = RecoContext(**(ctx or {}))
    if not ctx.mode:
        ctx.mode = "daily"

    print(f"[ENGINE] Context: location={ctx.location}, date={ctx.date}, mode={ctx.mode}")
    if hasattr(ctx, "user_preferences") and ctx.user_preferences:
        print(f"[ENGINE] User preferences: {ctx.user_preferences[:100]}...")
    
    t0 = time.time()

    # Persist request log
    ctx_dict = {
        "location": ctx.location,
        "date": ctx.date,
        "activities": ctx.activities,
        "budget": ctx.budget,
        "duration_days": getattr(ctx, "duration_days", 1),
        "mode": ctx.mode,
    }
    if hasattr(ctx, "user_preferences") and ctx.user_preferences:
        ctx_dict["user_preferences"] = ctx.user_preferences
    req = RecommendationRequest(
        req_id=_uuid(),
        user_id=user_id or "anonymous",
        mode=ctx.mode,
        context=ctx_dict,
    )
    db.session.add(req)
    db.session.commit()
    print(f"[ENGINE] Request logged with req_id={req.req_id}")

    # Weather & preference & policy
    print("[ENGINE] Step 1: Getting weather...")
    weather = _forecast.get_weather(ctx, user_id)
    print(f"[ENGINE] Weather: temp_min={weather.temp_min}, temp_max={weather.temp_max}, rain_prob={weather.rain_prob}")
    
    print("[ENGINE] Step 2: Getting user preferences...")
    pref = StylePreference.query.filter_by(user_id=user_id).first() if user_id else None
    print(f"[ENGINE] User preferences: {'found' if pref else 'none'}")
    
    print("[ENGINE] Step 3: Getting policy for mode...")
    policy = get_policy_for_mode(ctx.mode)
    print(f"[ENGINE] Policy: budget_weight={policy.budget_weight}")

    # Generate candidates, check constraints, and score
    # Generate a bit more than topn to account for constraint filtering, but cap at 10 max
    generate_k = min(topn + 2, 10)  # Generate topn+2, but max 10 outfits
    print(f"[ENGINE] Step 4: Generating candidate outfits (k={generate_k}, will return top {topn})...")
    candidates = _gen.generate(user_id or "anonymous", ctx, k=generate_k)
    print(f"[ENGINE] Generated {len(candidates)} candidate outfits")
    
    if len(candidates) == 0:
        print("[ENGINE] ⚠️ WARNING: No candidates generated! Check inventory or generation logic.")
    
    ranked: List[tuple[float, CandidateOutfit]] = []
    diags_per_outfit = {}
    passed_constraints = 0
    
    print("[ENGINE] Step 5: Checking constraints and scoring...")
    for idx, c in enumerate(candidates):
        ok, _violations = _ck.check(c, weather, pref, ctx, policy)
        if not ok:
            if idx < 3:  # Log first few failures for debugging
                print(f"[ENGINE]   Candidate {idx+1} failed constraints: {len(_violations)} violations")
            continue
        passed_constraints += 1

        # Simple scoring: base 50 + budget fit (the closer the better, up to +30)
        score = 50.0
        if ctx.budget is not None:
            try:
                budget_delta = abs(float(c.price) - float(ctx.budget))
                budget_component = max(0.0, 30.0 - min(budget_delta, 30.0))
                # Apply policy weight to budget component
                score += policy.budget_weight * budget_component
            except Exception:
                pass

        ranked.append((score, c))
        # Record diagnostics (temporary, will be aligned with final order)
        diags_per_outfit[_item_key(c)] = {
            "score": score,
            "violations": [v.__dict__ for v in _violations],
        }

    print(f"[ENGINE] {passed_constraints} candidates passed constraints out of {len(candidates)}")

    # Sort to get preliminary ranking
    ranked.sort(key=lambda x: x[0], reverse=True)
    results: List[CandidateOutfit] = [c for _, c in ranked]
    score_map = { _item_key(c): s for s, c in ranked }  # used when persisting scores
    print(f"[ENGINE] After ranking: {len(results)} outfits remain")

    # Similar-context pin: move user's last selection to the first position if exists
    if user_id and results:
        try:
            bkt = ctx_bucket(ctx.mode, ctx, weather)
            last = (OutfitSelection.query
                    .filter_by(user_id=user_id, mode=ctx.mode, ctx_bucket=bkt)
                    .order_by(OutfitSelection.created_at.desc())
                    .first())
            if last:
                pinned = _to_candidate_outfit_from_json(last.items, last.price)
                results = [pinned] + [r for r in results if not _same_items(r, pinned)]
        except Exception:
            pass  # be tolerant to unexpected errors

    # Travel mode: build packing list
    packing = []
    if ctx.mode == "travel" and results:
        print(f"[PACKING] 🧳 Packing Agent called (legacy path): mode=travel, {len(results)} outfits")
        packing = _pack.build(results[:topn], ctx, weather, user_id)
        print(f"[ENGINE] Packing Agent completed: {len(packing)} items in packing list")
    elif ctx.mode != "travel":
        print(f"[PACKING] ⏭️  Packing Agent SKIPPED (legacy path): mode={ctx.mode} (only runs in 'travel' mode)")
    elif not results:
        print(f"[PACKING] ⏭️  Packing Agent SKIPPED (legacy path): no outfits to pack")

    # Build explanation and persist top-n results (final order)
    final = results[:topn]
    diagnostics = []
    for idx, c in enumerate(final, start=1):
        db.session.add(RecommendationResult(
            req_id=req.req_id,
            rank=idx,
            score=float(score_map.get(_item_key(c), 0.0)),
            outfit={"items": [i.__dict__ for i in c.items], "price": float(c.price or 0.0)}
        ))
        diag = diags_per_outfit.get(_item_key(c), {"score": 0.0, "violations": []})
        explanation = ""
        if diag["violations"]:
            # Use first two violations/suggestions as short explanation
            msgs = [v.get("message", v.get("code", "")) for v in diag["violations"]][:2]
            explanation = "; ".join(msgs)
        else:
            explanation = "Fits policies and context"
        diag["explanation"] = explanation
        diagnostics.append(diag)
    req.latency_ms = (time.time() - t0) * 1000.0
    db.session.commit()

    print(f"[ENGINE] ========== Final results ==========")
    print(f"[ENGINE] Returning {len(final)} outfits, {len(packing)} packing items")
    print(f"[ENGINE] ===================================")
    
    return final, packing, weather, diagnostics
