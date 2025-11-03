#!/usr/bin/env python3
"""Simple script to test image generation with a single request.
Usage: python test_image_simple.py
"""
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

def test_single_image():
    """Generate a single outfit image for testing."""
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ ERROR: OPENAI_API_KEY not set in .env file")
        return
    
    # Enable image generation for this test
    os.environ["GENERATE_OUTFIT_IMAGES"] = "true"
    
    from app.services.reco.agents.types import CandidateOutfit, CandidateItem
    from app.services.reco.image_generation import generate_outfit_image
    
    # Create a simple test outfit
    outfit = CandidateOutfit(
        items=[
            CandidateItem(name="Lightweight Cotton Button-Up", category="top", color="white", price=35.0),
            CandidateItem(name="Slim Fit Chinos", category="pant", color="navy", price=45.0),
            CandidateItem(name="Classic Leather Loafers", category="shoe", color="black", price=40.0),
        ],
        price=120.0
    )
    
    print("🎨 Generating image for outfit...")
    print(f"   - {outfit.items[0].name} ({outfit.items[0].color})")
    print(f"   - {outfit.items[1].name} ({outfit.items[1].color})")
    print(f"   - {outfit.items[2].name} ({outfit.items[2].color})")
    print(f"   Total: ${outfit.price}\n")
    
    image_url = generate_outfit_image(outfit)
    
    if image_url:
        print(f"✅ Success! Image generated:")
        print(f"   URL: {image_url}")
    else:
        print("❌ Failed to generate image")
    
    return image_url

if __name__ == "__main__":
    test_single_image()

