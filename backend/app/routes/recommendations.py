# app/routes/recommendations.py
import os
from flask import Blueprint, request, jsonify
from uuid import uuid4

from app.services.reco.engine import recommend
from app.services.reco.agents.types import RecoContext
from app.extensions import db
from app.models.reco import OutfitSelection, RecommendationRequest, RecommendationResult
from app.models.catalog import CatalogItem
from app.services.reco.similarity import ctx_bucket

reco_bp = Blueprint("reco", __name__, url_prefix="/recommendations")

@reco_bp.post("/")
def post_recommendations():
    import time
    route_start_time = time.time()
    print("[ROUTE] ========== POST /recommendations/ called ==========")
    payload = request.get_json(silent=True) or {}
    print(f"[ROUTE] Received payload: {payload}")

    user_id = payload.get("user_id") or "anonymous"
    topn = int(payload.get("topn", 5))
    print(f"[ROUTE] user_id={user_id}, topn={topn}")
    
    # Timeout control for travel mode (must complete within 25s to avoid Next.js 30s timeout)
    MAX_TRAVEL_TIMEOUT = 25.0  # Leave 5s buffer

    # Build context: body.context + top-level mode (default to 'daily' if missing)
    ctx = RecoContext(**(payload.get("context") or {}))
    if not ctx.mode:
        ctx.mode = payload.get("mode", "daily")
    print(f"[ROUTE] Context: location={ctx.location}, date={ctx.date}, mode={ctx.mode}")
    if ctx.user_preferences:
        print(f"[ROUTE] User preferences: {ctx.user_preferences[:100]}...")  # Log first 100 chars

    print("[ROUTE] Calling recommend()...")
    
    # Check timeout for travel mode
    if ctx.mode == "travel":
        elapsed = time.time() - route_start_time
        if elapsed > MAX_TRAVEL_TIMEOUT:
            print(f"[ROUTE] ⚠️ Already {elapsed:.1f}s elapsed before recommend(), timeout risk!")
    
    results, packing, weather, diagnostics = recommend(user_id, ctx, topn=topn)
    
    # Check timeout after recommend()
    if ctx.mode == "travel":
        elapsed = time.time() - route_start_time
        print(f"[ROUTE] ⏱️ After recommend(): {elapsed:.1f}s elapsed (max: {MAX_TRAVEL_TIMEOUT}s)")
        if elapsed > MAX_TRAVEL_TIMEOUT:
            print(f"[ROUTE] ⚠️ WARNING: Exceeded {MAX_TRAVEL_TIMEOUT}s timeout threshold!")
    
    print(f"[ROUTE] Got {len(results)} results from recommend()")

    # Serialization helpers
    def _ser_item(it):
        return {
            "sku": getattr(it, "sku", None),
            "name": it.name,
            "category": it.category,
            "color": getattr(it, "color", None),
            "price": float(it.price),
        }

    def _ser_outfit(o, diag: dict | None = None, image_url: str | None = None):
        diag = diag or {}
        outfit_dict = {
            "items": [_ser_item(i) for i in o.items],
            "price": float(o.price),
            "violations": diag.get("violations", []),
            "explanation": diag.get("explanation"),
            "score": diag.get("score"),
        }
        if image_url:
            outfit_dict["image_url"] = image_url
        return outfit_dict

    # Optionally generate images (controlled by env var)
    # For travel mode: skip image generation to ensure response within 30s
    # Image generation takes 20-90s, which exceeds Next.js proxy timeout
    image_urls = []
    generate_images_enabled = os.getenv("GENERATE_OUTFIT_IMAGES", "false").lower() in {"1", "true", "yes"}
    
    # Disable image generation for travel mode to meet 30s timeout requirement
    if ctx.mode == "travel":
        print(f"[ROUTE] ⚠️ Image generation disabled for travel mode (to ensure <30s response time)")
        generate_images_enabled = False
    
    print(f"[ROUTE] Image generation enabled: {generate_images_enabled}")
    
    if generate_images_enabled:
        try:
            from app.services.reco.image_generation import generate_outfit_image
            if results:
                print(f"[ROUTE] Generating image for first outfit...")
                # Only generate image for the top (first) outfit
                img_url = generate_outfit_image(results[0])
                if img_url:
                    print(f"[ROUTE] ✅ Image generated successfully: {img_url[:50]}...")
                    image_urls = [img_url] + [None] * (len(results) - 1)
                else:
                    print(f"[ROUTE] ⚠️ Image generation returned None (check OPENAI_API_KEY)")
                    image_urls = [None] * len(results)
            else:
                image_urls = []
        except Exception as e:
            print(f"[ROUTE] ❌ Image generation failed: {e}")
            import traceback
            traceback.print_exc()
            image_urls = [None] * len(results) if results else []
    else:
        print(f"[ROUTE] Image generation disabled (set GENERATE_OUTFIT_IMAGES=true to enable)")

    response_data = {
        # Note: This is a client trace ID, not the RecommendationRequest.req_id in DB
        "client_req_id": str(uuid4()),
        "results": [_ser_outfit(o, diagnostics[idx] if idx < len(diagnostics) else None, image_urls[idx] if idx < len(image_urls) else None) for idx, o in enumerate(results)],
        "packing": packing,
        "weather": (weather.__dict__ if weather else None),
    }
    
    total_duration = time.time() - route_start_time
    print(f"[ROUTE] Returning response with {len(response_data['results'])} results")
    print(f"[ROUTE] Weather data: {response_data['weather']}")
    
    # Log packing list for travel mode
    if ctx.mode == "travel":
        packing_count = len(packing) if packing else 0
        print(f"[ROUTE] 📦 Packing list: {packing_count} items")
        if packing_count > 0:
            print(f"[ROUTE]   First few items: {[item.get('name', 'N/A') for item in packing[:3]]}")
        else:
            print(f"[ROUTE] ⚠️ WARNING: Packing list is empty for travel mode!")
    
    # Log total duration for travel mode
    if ctx.mode == "travel":
        print(f"[ROUTE] ⏱️ Total duration: {total_duration:.1f}s {'✅' if total_duration < MAX_TRAVEL_TIMEOUT else '⚠️ EXCEEDED TIMEOUT'}")
        if total_duration > MAX_TRAVEL_TIMEOUT:
            print(f"[ROUTE] ⚠️ WARNING: Response took {total_duration:.1f}s, may exceed Next.js 30s timeout!")
    
    return jsonify(response_data), 200


@reco_bp.post("/select")
def post_select_outfit():
    payload = request.get_json(silent=True) or {}
    user_id = payload.get("user_id")
    mode = payload.get("mode", "daily")
    items = payload.get("items") or []
    price = payload.get("price")
    context = payload.get("context") or {}

    if not user_id or not items:
        return jsonify({"error": "user_id and items are required"}), 400

    # Build ctx_bucket using same logic as engine
    try:
        ctx = RecoContext(**context)
        if not ctx.mode:
            ctx.mode = mode
        bucket = ctx_bucket(ctx.mode, ctx, None)
    except Exception:
        bucket = f"{mode}:generic"

    sel = OutfitSelection(
        user_id=user_id,
        mode=mode,
        items=items,
        price=price,
        ctx_bucket=bucket,
        ctx_snapshot=context,
    )
    db.session.add(sel)
    db.session.commit()
    return jsonify({"status": "ok", "selection_id": sel.id}), 201


@reco_bp.get("/selections")
def get_selections():
    user_id = request.args.get("user_id")
    limit = int(request.args.get("limit", 20))
    q = OutfitSelection.query
    if user_id:
        q = q.filter_by(user_id=user_id)
    rows = (q.order_by(OutfitSelection.created_at.desc()).limit(min(limit, 100)).all())
    def ser(x: OutfitSelection):
        return {
            "id": x.id,
            "user_id": x.user_id,
            "mode": x.mode,
            "items": x.items,
            "price": float(x.price) if x.price is not None else None,
            "ctx_bucket": x.ctx_bucket,
            "created_at": x.created_at.isoformat() if x.created_at else None,
        }
    return jsonify([ser(r) for r in rows]), 200


@reco_bp.get("/requests")
def get_requests():
    limit = int(request.args.get("limit", 20))
    include_results = request.args.get("include_results", "false").lower() in {"1", "true", "yes"}
    reqs = (RecommendationRequest.query
            .order_by(RecommendationRequest.created_at.desc())
            .limit(min(limit, 100)).all())
    out = []
    for r in reqs:
        item = {
            "req_id": r.req_id,
            "user_id": r.user_id,
            "mode": r.mode,
            "context": r.context,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "latency_ms": r.latency_ms,
        }
        if include_results:
            res = (RecommendationResult.query
                   .filter_by(req_id=r.req_id)
                   .order_by(RecommendationResult.rank.asc()).all())
            item["results"] = [
                {
                    "rank": x.rank,
                    "score": x.score,
                    "outfit": x.outfit,
                    "created_at": x.created_at.isoformat() if x.created_at else None,
                }
                for x in res
            ]
        out.append(item)
    return jsonify(out), 200


@reco_bp.get("/catalog")
def get_catalog_items():
    limit = int(request.args.get("limit", 20))
    q = CatalogItem.query.order_by(CatalogItem.updated_at.desc()).limit(min(limit, 100))
    rows = q.all()
    return jsonify([x.to_dict() for x in rows]), 200
@reco_bp.get("/last-saved")
def last_saved():
    uid = current_user_id_str()
    rec = (
        OutfitSelection.query
        .filter_by(user_id=uid)
        .order_by(OutfitSelection.created_at.desc())
        .first()
    )
    if not rec:
        return jsonify(None), 200

    return jsonify({
        "id": rec.id,
        "user_id": rec.user_id,
        "mode": rec.mode,
        "items": rec.items,  
        "price": float(rec.price) if rec.price is not None else None,
        "ctx_bucket": rec.ctx_bucket,
        "createdAt": rec.created_at.isoformat() if rec.created_at else None,
    }), 200