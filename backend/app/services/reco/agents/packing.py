import os
import json
from collections import Counter
from typing import List, Dict, Any
from .types import CandidateOutfit, RecoContext, Weather
from app.services.ai.client import llm, LLMError

class PackingOptimizerAgent:
    """Enhanced packing optimizer with AI-powered smart packing suggestions."""
    
    def __init__(self):
        self._debug_on = os.getenv("AGENT_DEBUG", "false").lower() in {"1", "true", "yes"}
        self._enable_ai_optimization = os.getenv("PACKING_AI_ENHANCED", "true").lower() in {"1", "true", "yes"}
        
        if self._debug_on:
            if self._enable_ai_optimization:
                print("[PACKING] AI optimization enabled")
            else:
                print("[PACKING] Using simple counter-based packing")
    
    def _simple_packing(self, outfits: List[CandidateOutfit], ctx: RecoContext) -> List[Dict[str, Any]]:
        """Simple counter-based packing (fallback method).
        
        Args:
            outfits: List of recommended outfits
            ctx: Recommendation context
        
        Returns:
            List of packing items with quantities
        """
        cnt = Counter()
        for o in outfits:
            for it in o.items:
                cnt[it.name] += 1
        days = max(1, ctx.duration_days)
        return [{"name": n, "qty": min(c, days), "reason": "simple_count"} for n, c in cnt.items()]
    
    def _ai_optimize_packing(
        self,
        outfits: List[CandidateOutfit],
        ctx: RecoContext,
        weather: Weather
    ) -> List[Dict[str, Any]]:
        """Use AI to optimize packing considering reuse, weather, activities, etc.
        
        Args:
            outfits: List of recommended outfits
            ctx: Recommendation context with activities, duration, etc.
            weather: Weather forecast
        
        Returns:
            List of optimized packing items with quantities and reasons
        """
        if not self._enable_ai_optimization:
            return []
        
        try:
            print(f"[PACKING] 🤖 CALLING AI MODEL for packing optimization: {len(outfits)} outfits, {ctx.duration_days} days")
            
            # Prepare outfit data for AI
            outfits_data = []
            for o in outfits:
                outfits_data.append({
                    "items": [
                        {
                            "name": it.name,
                            "category": it.category,
                            "color": it.color,
                            "price": it.price
                        }
                        for it in o.items
                    ],
                    "price": o.price
                })
            
            system = """You are a travel packing optimization expert. Analyze outfits and create an optimized packing list that:
1. Maximizes item reuse across multiple days
2. Minimizes total items while maintaining outfit variety
3. Considers weather conditions (temperature, rain probability)
4. Considers travel duration and activities
5. Suggests appropriate quantities for each item type

You must return valid JSON format only."""
            
            user = f"""Optimize packing list for a {ctx.duration_days}-day trip to {ctx.location or 'destination'}.

Weather forecast:
- Temperature: {weather.temp_min}°C to {weather.temp_max}°C
- Rain probability: {weather.rain_prob * 100:.0f}%
- Wind: {weather.wind:.1f} km/h

Activities: {', '.join(ctx.activities) if ctx.activities else 'general travel'}

Recommended outfits ({len(outfits)}):
{json.dumps(outfits_data, indent=2)}

Consider:
- Base items (tops, bottoms) can often be reused 2-3 times if not heavily soiled
- Outerwear may be needed less frequently depending on weather
- Underwear and socks: typically need one per day
- Shoes: usually 1-2 pairs depending on activities
- Accessories: minimize duplicates

Return JSON exactly as:
{{
  "items": [
    {{
      "name": "<item name>",
      "qty": <optimized quantity>,
      "reason": "<brief explanation why this quantity>"
    }}
  ],
  "total_items": <total count>,
  "optimization_note": "<summary of optimization strategy>"
}}"""
            
            schema = """{
  "items": [{"name": "T-shirt", "qty": 3, "reason": "Can be reused 2-3 times"}],
  "total_items": 10,
  "optimization_note": "Optimized for 5-day trip with item reuse"
}"""
            
            result = llm.json_chat(system, user, schema)
            
            packing_items = result.get("items", [])
            total_items = sum(item.get("qty", 1) for item in packing_items)
            print(f"[PACKING] ✅ AI MODEL SUCCESS: optimized {len(packing_items)} unique items, total {total_items} pieces")
            
            if result.get("optimization_note"):
                print(f"[PACKING] 📝 AI reasoning: {result['optimization_note']}")
            
            if self._debug_on:
                for item in packing_items[:3]:  # Show first 3 items
                    print(f"[PACKING]   - {item.get('name')}: {item.get('qty')}x ({item.get('reason', 'N/A')})")
            
            # Convert to our format
            packing_list = []
            for item in packing_items:
                packing_list.append({
                    "name": item.get("name", ""),
                    "qty": int(item.get("qty", 1)),
                    "reason": item.get("reason", "ai_optimized")
                })
            
            return packing_list
            
        except LLMError as e:
            print(f"[PACKING] ❌ AI MODEL FAILED (LLMError): {e}, falling back to simple packing")
            return []
        except Exception as e:
            print(f"[PACKING] ❌ AI MODEL ERROR: {e}, falling back to simple packing")
            return []
    
    def build(
        self,
        outfits: List[CandidateOutfit],
        ctx: RecoContext,
        weather: Weather = None,
        user_id: str = None
    ) -> List[Dict[str, Any]]:
        """Build optimized packing list for travel mode.
        
        Args:
            outfits: List of recommended outfits
            ctx: Recommendation context
            weather: Optional weather forecast (if not provided, will try to get it)
            user_id: Optional user ID for cache validation when fetching weather
        
        Returns:
            List of packing items with optimized quantities
        """
        if not outfits:
            return []
        
        # If weather not provided, try to get it
        if weather is None:
            try:
                from .forecast import ForecastReasoningAgent
                forecast_agent = ForecastReasoningAgent()
                weather = forecast_agent.get_weather(ctx, user_id)
            except Exception:
                # Create default weather if can't fetch
                weather = Weather(temp_min=15.0, temp_max=25.0, rain_prob=0.2, wind=10.0)
        
        # Try AI optimization first
        if self._enable_ai_optimization:
            print(f"[PACKING] 🔍 AI optimization enabled, attempting AI-powered packing...")
            ai_result = self._ai_optimize_packing(outfits, ctx, weather)
            if ai_result:
                print(f"[PACKING] ✅ Using AI-optimized packing list ({len(ai_result)} items)")
                return ai_result
            else:
                print(f"[PACKING] ⚠️  AI optimization failed or disabled, falling back to simple packing")
        else:
            print(f"[PACKING] ⚠️  AI optimization disabled (PACKING_AI_ENHANCED=false), using simple counter-based packing")
        
        # Fallback to simple packing
        simple_result = self._simple_packing(outfits, ctx)
        simple_total = sum(item.get("qty", 1) for item in simple_result)
        print(f"[PACKING] 📦 Simple packing: {len(simple_result)} unique items, total {simple_total} pieces")
        return simple_result
