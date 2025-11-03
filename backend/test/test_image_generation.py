"""Test image generation functionality (optional, will call DALL-E API)."""
import os
import pytest
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from backend directory
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

from app.services.reco.agents.types import CandidateOutfit, CandidateItem
from app.services.reco.image_generation import generate_outfit_image


def test_image_generation_single_outfit(monkeypatch):
    """Test image generation for a single outfit.
    
    NOTE: This test will actually call DALL-E API and incur costs.
    Set GENERATE_OUTFIT_IMAGES=true and OPENAI_API_KEY to run this test.
    """
    # Check environment variables
    generate_images = os.getenv("GENERATE_OUTFIT_IMAGES", "false").lower()
    api_key = os.getenv("OPENAI_API_KEY")
    
    print(f"\n[DEBUG] GENERATE_OUTFIT_IMAGES={generate_images}")
    print(f"[DEBUG] OPENAI_API_KEY present: {bool(api_key)}")
    
    # Skip test if image generation is not enabled
    if generate_images not in {"1", "true", "yes"}:
        pytest.skip(f"Image generation not enabled (set GENERATE_OUTFIT_IMAGES=true, current value: {generate_images})")
    
    if not api_key:
        pytest.skip("OPENAI_API_KEY not set")
    
    # Create a test outfit
    outfit = CandidateOutfit(
        items=[
            CandidateItem(name="Classic White T-Shirt", category="top", color="white", price=25.0),
            CandidateItem(name="Slim Fit Jeans", category="pants", color="blue", price=60.0),
            CandidateItem(name="White Sneakers", category="shoes", color="white", price=80.0),
        ],
        price=165.0
    )
    
    # Generate image
    image_url = generate_outfit_image(outfit)
    
    # Verify result
    assert image_url is not None
    assert isinstance(image_url, str)
    assert image_url.startswith("http")
    print(f"\n✅ Generated image URL: {image_url}")


def test_image_generation_without_api_key():
    """Test that image generation gracefully fails without API key."""
    # Temporarily remove API key
    original_key = os.environ.pop("OPENAI_API_KEY", None)
    try:
        outfit = CandidateOutfit(
            items=[
                CandidateItem(name="Test Shirt", category="top", color="red", price=20.0),
                CandidateItem(name="Test Pants", category="pants", color="black", price=40.0),
            ],
            price=60.0
        )
        
        image_url = generate_outfit_image(outfit)
        assert image_url is None  # Should return None without API key
    finally:
        # Restore API key
        if original_key:
            os.environ["OPENAI_API_KEY"] = original_key

