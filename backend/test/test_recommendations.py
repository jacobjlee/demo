from datetime import date

import pytest


def _seed_inventory():
    from app.extensions import db
    from app.models.catalog import CatalogItem

    items = [
        CatalogItem(
            retailer_id="R1", sku="T001", name="Basic Tee", category="top",
            color="white", size="M", price=19.9, stock=10
        ),
        CatalogItem(
            retailer_id="R1", sku="P001", name="Slim Pants", category="pants",
            color="black", size="M", price=39.9, stock=8
        ),
        CatalogItem(
            retailer_id="R1", sku="S001", name="Casual Shoes", category="shoes",
            color="white", size="42", price=49.9, stock=5
        ),
        CatalogItem(
            retailer_id="R1", sku="O001", name="Denim Jacket", category="outer",
            color="blue", size="M", price=59.9, stock=3
        ),
    ]
    db.session.add_all(items)
    db.session.commit()


def test_recommendations_daily_basic(test_app):
    _seed_inventory()

    client = test_app.test_client()
    payload = {
        "user_id": "u-test",
        "topn": 3,
        "mode": "daily",
        "context": {
            "location": "Sydney",
            "date": str(date.today()),
            "activities": ["commute", "office"],
            "budget": 120.0,
        },
    }

    resp = client.post("/recommendations/", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()

    assert "client_req_id" in data
    assert isinstance(data.get("results"), list)
    assert 0 <= len(data["results"]) <= payload["topn"]

    # Validate one outfit shape if present
    if data["results"]:
        outfit = data["results"][0]
        assert isinstance(outfit.get("items"), list) and len(outfit["items"]) >= 2
        assert isinstance(outfit.get("price"), (int, float))
        # Optional diagnostics fields (if route includes them)
        # Do not fail if absent
        _ = outfit.get("violations")
        _ = outfit.get("explanation")
        _ = outfit.get("score")

    # Weather always provided by forecast agent
    weather = data.get("weather")
    assert weather is None or {
        "temp_min", "temp_max", "rain_prob", "wind"
    }.issubset(set(weather.keys()))


def test_recommendations_travel_returns_packing(test_app):
    _seed_inventory()

    client = test_app.test_client()
    payload = {
        "user_id": "u-travel",
        "topn": 2,
        "mode": "travel",
        "context": {
            "location": "Melbourne",
            "date": str(date.today()),
            "activities": ["sightseeing"],
            "budget": 200.0,
            "duration_days": 3,
        },
    }

    resp = client.post("/recommendations/", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()

    assert isinstance(data.get("results"), list)
    assert isinstance(data.get("packing"), list)
    # When travel mode and there are results, packing should be computed (may be empty if no results)
    if data["results"]:
        assert data["packing"] is not None


