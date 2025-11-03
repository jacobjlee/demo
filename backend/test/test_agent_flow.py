import os
import time


def test_agent_virtual_generate_and_save(test_app, monkeypatch):
    # Enable agent + virtual items + debug for this test run
    monkeypatch.setenv("AGENT_ENABLED", "true")
    monkeypatch.setenv("AGENT_VIRTUAL_ITEMS", "true")
    monkeypatch.setenv("AGENT_DEBUG", "true")

    client = test_app.test_client()

    # Create a real user first (for end-to-end realism)
    from app.extensions import db
    from app.models.base_user import BaseUser
    with test_app.app_context():
        unique_email = f"agent+{int(time.time())}@test.com"
        user = BaseUser(email=unique_email, display_name="AgentUser")
        user.set_password("pwd12345")
        db.session.add(user)
        db.session.commit()
        user_id = str(getattr(user, "id", "u-test"))

    # 1) User requests recommendations
    payload = {
        "user_id": user_id,
        "mode": "daily",
        "context": {
            "location": "Sydney",
            "date": "2025-11-01",
            "activities": ["commute", "office"],
            "budget": 120,
        },
    }
    r = client.post("/recommendations/", json=payload)
    assert r.status_code == 200
    data = r.get_json()

    # Print full response for visibility
    print("/recommendations response:", data)

    # Should generate at least one virtual outfit
    assert isinstance(data.get("results"), list)
    assert len(data["results"]) >= 1
    first = data["results"][0]
    assert isinstance(first.get("items"), list) and len(first["items"]) >= 2
    assert isinstance(first.get("price"), (int, float))

    # 2) User selects one outfit and save to DB
    sel_payload = {
        "user_id": user_id,
        "mode": "daily",
        "items": first["items"],
        "price": first["price"],
        "context": payload["context"],
    }
    r2 = client.post("/recommendations/select", json=sel_payload)
    assert r2.status_code == 201
    sel = r2.get_json()
    assert "selection_id" in sel

    # 3) Verify saved selection in DB
    from app.models.reco import OutfitSelection
    with test_app.app_context():
        count = db.session.query(OutfitSelection).filter_by(user_id=user_id, mode="daily").count()
        assert count >= 1

    # Print a short trace to help manual inspection
    print("Agent generated items:", [it["name"] for it in first["items"]])
    print("Saved selection id:", sel["selection_id"])


def test_agent_demo_full_journey(test_app, monkeypatch):
    """A verbose end-to-end demo to showcase Perception / Decision / Interaction.
    Run with -s to print details for tutors.
    """
    # Perception toggles
    monkeypatch.setenv("AGENT_ENABLED", "true")
    monkeypatch.setenv("AGENT_VIRTUAL_ITEMS", "true")  # no catalog dependency
    monkeypatch.setenv("AGENT_DEBUG", "true")          # show internal trace

    client = test_app.test_client()

    # Create a user
    from app.extensions import db
    from app.models.base_user import BaseUser
    with test_app.app_context():
        unique_email = f"demo+{int(time.time())}@test.com"
        user = BaseUser(email=unique_email, display_name="DemoUser")
        user.set_password("pwd12345")
        db.session.add(user)
        db.session.commit()
        user_id = str(getattr(user, "id", "demo"))
    print("User ID:", user_id)
    print("\n===== 1) Perception: context ingestion (daily) =====")
    daily_ctx = {
        "location": "Sydney",
        "date": "2025-11-01",
        "activities": ["commute", "office"],
        "budget": 120,
    }
    r1 = client.post("/recommendations/", json={
        "user_id": user_id,
        "topn": 1,
        "mode": "daily",
        "context": daily_ctx,
    })
    assert r1.status_code == 200
    d1 = r1.get_json()
    print("response:", d1)
    assert d1.get("results") and len(d1["results"]) == 1
    first = d1["results"][0]
    assert first["items"] and isinstance(first["price"], (int, float))
    print("items:", first["items"])  # Decision output
    print("explanation:", first.get("explanation"))
    print("score:", first.get("score"))
    print("weather:", d1.get("weather"))  # Perception result

    print("\n===== 2) Decision sensitivity: budget changed (daily, budget=60) =====")
    low_budget_ctx = dict(daily_ctx)
    low_budget_ctx["budget"] = 60
    r2 = client.post("/recommendations/", json={
        "user_id": user_id,
        "topn": 1,
        "mode": "daily",
        "context": low_budget_ctx,
    })
    assert r2.status_code == 200
    d2 = r2.get_json()
    print("response:", d2)
    assert d2.get("results")
    first2 = d2["results"][0]
    print("items:", first2["items"])
    print("explanation:", first2.get("explanation"))  # may reflect budget fit
    print("score:", first2.get("score"))

    print("\n===== 3) Task planning: travel mode + packing =====")
    travel_ctx = {
        "location": "Sydney",
        "date": "2025-11-01",
        "activities": ["tour"],
        "budget": 200,
        "duration_days": 3,
    }
    r3 = client.post("/recommendations/", json={
        "user_id": user_id,
        "topn": 1,
        "mode": "travel",
        "context": travel_ctx,
    })
    assert r3.status_code == 200
    d3 = r3.get_json()
    print("response:", d3)
    assert isinstance(d3.get("packing"), list)
    print("packing:", d3.get("packing"))

    print("\n===== 4) Interaction: persist selection to OutfitSelection =====")
    sel_payload = {
        "user_id": user_id,
        "mode": "daily",
        "items": first["items"],
        "price": first["price"],
        "context": daily_ctx,
    }
    r4 = client.post("/recommendations/select", json=sel_payload)
    assert r4.status_code == 201
    sel = r4.get_json()
    print("selection id:", sel.get("selection_id"))

    # Verify saved selection
    from app.models.reco import OutfitSelection
    with test_app.app_context():
        count = db.session.query(OutfitSelection).filter_by(user_id=user_id, mode="daily").count()
        print("saved selections count:", count)
        assert count >= 1


