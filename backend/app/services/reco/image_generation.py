"""Image generation service for virtual outfits using AI.
Supports multiple providers: OpenAI DALL-E, Stable Diffusion, etc.
"""
import os
import base64
from typing import Optional, List
from app.services.reco.agents.types import CandidateOutfit


def generate_outfit_image(outfit: CandidateOutfit, style: str = "realistic fashion photography") -> Optional[str]:
    """Generate an image for an outfit using OpenAI DALL-E.
    
    Args:
        outfit: The CandidateOutfit to generate image for
        style: Image style description
    
    Returns:
        Image URL or None if generation fails
    """
    try:
        from openai import OpenAI
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return None
        
        client = OpenAI(api_key=api_key)
        
        # Build description from outfit items
        items_desc = []
        for item in outfit.items:
            desc = f"{item.name}"
            if item.color:
                desc += f" in {item.color}"
            desc += f" ({item.category})"
            items_desc.append(desc)
        
        prompt = f"""A professional fashion outfit photograph showing: {', '.join(items_desc)}.
Style: {style}. Clean white background. Professional lighting. High quality product photography."""
        
        # Generate image
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1024",
            quality="standard",
            n=1,
        )
        
        image_url = response.data[0].url
        return image_url
        
    except Exception as e:
        print(f"[IMAGE_GEN] Failed to generate image: {e}")
        return None


def generate_outfit_image_stable_diffusion(outfit: CandidateOutfit, style: str = "realistic fashion photography") -> Optional[str]:
    """Generate image using Stable Diffusion API (alternative to DALL-E).
    
    Requires: STABLE_DIFFUSION_API_KEY or STABLE_DIFFUSION_API_URL environment variable.
    """
    # Example implementation using Replicate or Stability AI
    try:
        api_key = os.getenv("STABLE_DIFFUSION_API_KEY")
        api_url = os.getenv("STABLE_DIFFUSION_API_URL", "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image")
        
        if not api_key:
            return None
        
        # Build prompt
        items_desc = []
        for item in outfit.items:
            desc = f"{item.name}"
            if item.color:
                desc += f" in {item.color}"
            desc += f" ({item.category})"
            items_desc.append(desc)
        
        prompt = f"Professional fashion outfit photograph: {', '.join(items_desc)}. {style}. Clean white background. High quality."
        
        import requests
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "text_prompts": [{"text": prompt}],
            "cfg_scale": 7,
            "width": 1024,
            "height": 1024,
        }
        
        response = requests.post(api_url, headers=headers, json=data)
        if response.status_code == 200:
            result = response.json()
            # Return image URL or base64 data
            return result.get("artifacts", [{}])[0].get("base64")  # Or URL depending on API
        return None
        
    except Exception as e:
        print(f"[IMAGE_GEN] Stable Diffusion generation failed: {e}")
        return None


def generate_outfit_image_batch(outfits: List[CandidateOutfit], max_concurrent: int = 3) -> List[Optional[str]]:
    """Generate images for multiple outfits.
    
    Supports multiple providers based on environment variables:
    - GENERATE_IMAGES_PROVIDER=dalle (default, uses OpenAI DALL-E)
    - GENERATE_IMAGES_PROVIDER=stable-diffusion (uses Stable Diffusion)
    
    Args:
        outfits: List of CandidateOutfit objects
        max_concurrent: Maximum concurrent generations
    
    Returns:
        List of image URLs (or None if generation failed)
    """
    provider = os.getenv("GENERATE_IMAGES_PROVIDER", "dalle").lower()
    results = []
    
    for outfit in outfits:
        if provider == "stable-diffusion":
            img_url = generate_outfit_image_stable_diffusion(outfit)
        else:  # default to DALL-E
            img_url = generate_outfit_image(outfit)
        results.append(img_url)
    
    return results

