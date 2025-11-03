import datetime as dt
import os
import json
import requests
from typing import Optional, Dict, Any
from app.extensions import db
from app.models.reco import WeatherProfile
from .types import RecoContext, Weather
from app.services.ai.client import llm, LLMError

class ForecastReasoningAgent:
    """Enhanced weather agent with real API integration and AI-powered analysis."""
    
    def __init__(self):
        self._debug_on = os.getenv("AGENT_DEBUG", "false").lower() in {"1", "true", "yes"}
        self._weather_api_key = os.getenv("WEATHER_API_KEY", "")  # OpenWeatherMap API key
        self._use_weather_api = bool(self._weather_api_key)
        self._enable_ai_enhancement = os.getenv("WEATHER_AI_ENHANCED", "true").lower() in {"1", "true", "yes"}
        
        if self._debug_on:
            if self._use_weather_api:
                print("[FORECAST] Weather API enabled (OpenWeatherMap)")
            else:
                print("[FORECAST] Weather API disabled, using fallback/default values")
            if self._enable_ai_enhancement:
                print("[FORECAST] AI enhancement enabled")
    
    def _fetch_weather_api(self, location: str, date: str) -> Optional[Dict[str, Any]]:
        """Fetch weather data from OpenWeatherMap API.
        
        Args:
            location: Location name (e.g., "Sydney", "New York")
            date: Date string (e.g., "2024-01-15")
        
        Returns:
            Dictionary with weather data or None if API call fails
        """
        if not self._use_weather_api:
            return None
        
        try:
            # Parse date to check if it's in the future
            target_date = dt.datetime.strptime(date, "%Y-%m-%d").date()
            today = dt.date.today()
            
            # OpenWeatherMap free tier supports current weather and 5-day forecast
            # For current day or near future, use forecast API
            days_ahead = (target_date - today).days
            
            if days_ahead < 0:
                if self._debug_on:
                    print(f"[FORECAST] Date {date} is in the past, using default values")
                return None
            
            # Get current weather (for today) or forecast (for future dates)
            base_url = "https://api.openweathermap.org/data/2.5"
            
            if days_ahead == 0:
                # Current weather
                url = f"{base_url}/weather"
                params = {
                    "q": location,
                    "appid": self._weather_api_key,
                    "units": "metric"  # Celsius
                }
                response = requests.get(url, params=params, timeout=5)
                response.raise_for_status()
                data = response.json()
                
                temp = data["main"]["temp"]
                temp_min = data["main"]["temp_min"]
                temp_max = data["main"]["temp_max"]
                wind = data.get("wind", {}).get("speed", 0) * 3.6  # m/s to km/h
                rain_prob = 0.0
                
                # Check if it's raining
                if "rain" in data:
                    rain_prob = 0.8  # High probability if currently raining
                elif any(w["main"] == "Rain" for w in data.get("weather", [])):
                    rain_prob = 0.6
                
                return {
                    "temp_min": float(temp_min),
                    "temp_max": float(temp_max),
                    "rain_prob": rain_prob,
                    "wind": float(wind),
                    "source": "openweathermap_current"
                }
            
            elif days_ahead <= 5:
                # 5-day forecast
                url = f"{base_url}/forecast"
                params = {
                    "q": location,
                    "appid": self._weather_api_key,
                    "units": "metric"
                }
                response = requests.get(url, params=params, timeout=5)
                response.raise_for_status()
                data = response.json()
                
                # Find the forecast entry closest to target date
                target_datetime = dt.datetime.combine(target_date, dt.time(12, 0))
                closest_forecast = None
                min_diff = float('inf')
                
                for item in data.get("list", []):
                    forecast_time = dt.datetime.fromtimestamp(item["dt"])
                    diff = abs((forecast_time - target_datetime).total_seconds())
                    if diff < min_diff:
                        min_diff = diff
                        closest_forecast = item
                
                if closest_forecast:
                    temp_min = closest_forecast["main"]["temp_min"]
                    temp_max = closest_forecast["main"]["temp_max"]
                    wind = closest_forecast.get("wind", {}).get("speed", 0) * 3.6
                    
                    # Estimate rain probability from weather condition
                    weather_main = closest_forecast.get("weather", [{}])[0].get("main", "")
                    if weather_main == "Rain":
                        rain_prob = closest_forecast.get("pop", 0.7)  # Probability of precipitation
                    elif weather_main in ["Drizzle", "Thunderstorm"]:
                        rain_prob = 0.8
                    else:
                        rain_prob = closest_forecast.get("pop", 0.1)
                    
                    return {
                        "temp_min": float(temp_min),
                        "temp_max": float(temp_max),
                        "rain_prob": float(rain_prob),
                        "wind": float(wind),
                        "source": "openweathermap_forecast"
                    }
            
            else:
                # Beyond 5 days, API doesn't support, use AI prediction or defaults
                if self._debug_on:
                    print(f"[FORECAST] Date {date} is beyond 5 days, using AI prediction")
                return None
                
        except Exception as e:
            if self._debug_on:
                print(f"[FORECAST] Weather API error: {e}")
            return None
    
    def _ai_enhance_weather(self, location: str, date: str, base_weather: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Use AI to enhance or predict weather when API data is unavailable.
        
        Args:
            location: Location name
            date: Date string
            base_weather: Optional base weather data to enhance
        
        Returns:
            Enhanced weather data or None if AI fails
        """
        if not self._enable_ai_enhancement:
            return None
        
        try:
            # Determine if we need prediction or enhancement
            target_date = dt.datetime.strptime(date, "%Y-%m-%d").date()
            today = dt.date.today()
            days_ahead = (target_date - today).days
            
            print(f"[FORECAST] 🤖 CALLING AI MODEL for weather prediction: {location} on {date} (in {days_ahead} days)")
            
            system = "You are a weather prediction expert. Analyze location, date, and season to predict weather conditions. Output ONLY valid JSON."
            
            if base_weather:
                user = f"""Enhance this weather data for {location} on {date} (in {days_ahead} days):
Base data: {json.dumps(base_weather)}

Consider:
- Seasonal patterns for this location
- Typical weather variations
- Historical averages

Return JSON exactly as:
{{"temp_min": <number>, "temp_max": <number>, "rain_prob": <0-1>, "wind": <number>, "reasoning": "<brief explanation>"}}"""
            else:
                user = f"""Predict weather for {location} on {date} (in {days_ahead} days from today).

Consider:
- Location's climate zone and typical weather patterns
- Seasonal variations (month: {target_date.month})
- Typical temperature ranges and precipitation patterns

Return JSON exactly as:
{{"temp_min": <number>, "temp_max": <number>, "rain_prob": <0-1>, "wind": <number>, "reasoning": "<brief explanation>"}}"""
            
            schema = '{"temp_min": 15.0, "temp_max": 25.0, "rain_prob": 0.2, "wind": 10.0, "reasoning": "..."}'
            
            result = llm.json_chat(system, user, schema)
            
            source_type = "ai_enhanced" if base_weather else "ai_predicted"
            print(f"[FORECAST] ✅ AI MODEL SUCCESS: {source_type} - temp={result.get('temp_min')}~{result.get('temp_max')}°C, rain={result.get('rain_prob', 0)*100:.0f}%")
            
            if self._debug_on and result.get("reasoning"):
                print(f"[FORECAST] AI reasoning: {result['reasoning']}")
            
            return {
                "temp_min": float(result.get("temp_min", 15.0)),
                "temp_max": float(result.get("temp_max", 25.0)),
                "rain_prob": float(result.get("rain_prob", 0.2)),
                "wind": float(result.get("wind", 10.0)),
                "source": source_type
            }
            
        except LLMError as e:
            print(f"[FORECAST] ❌ AI MODEL FAILED (LLMError): {e}")
            return None
        except Exception as e:
            print(f"[FORECAST] ❌ AI MODEL ERROR: {e}")
            return None
    
    def _get_default_weather(self, location: str, date: str) -> Dict[str, Any]:
        """Get default/fallback weather data.
        
        Args:
            location: Location name
            date: Date string
        
        Returns:
            Default weather data
        """
        # Simple season-based defaults
        target_date = dt.datetime.strptime(date, "%Y-%m-%d").date()
        month = target_date.month
        
        # Southern hemisphere (assume Australia for default)
        if month in [12, 1, 2]:  # Summer
            return {"temp_min": 18.0, "temp_max": 28.0, "rain_prob": 0.3, "wind": 15.0}
        elif month in [3, 4, 5]:  # Autumn
            return {"temp_min": 12.0, "temp_max": 22.0, "rain_prob": 0.3, "wind": 12.0}
        elif month in [6, 7, 8]:  # Winter
            return {"temp_min": 8.0, "temp_max": 18.0, "rain_prob": 0.4, "wind": 18.0}
        else:  # Spring
            return {"temp_min": 12.0, "temp_max": 22.0, "rain_prob": 0.25, "wind": 15.0}
    
    def get_weather(self, ctx: RecoContext, user_id: str = None) -> Weather:
        """Get weather forecast for the given context.
        
        Priority:
        1. Database cache (if exists and recent, and same user)
        2. Weather API (OpenWeatherMap)
        3. AI-enhanced prediction
        4. Default/fallback values
        
        Args:
            ctx: Recommendation context with location and date
            user_id: Optional user ID - if different from cached user, skip cache
        
        Returns:
            Weather object with forecast data
        """
        location = ctx.location or "Sydney"  # Default location
        date = ctx.date or dt.date.today().strftime("%Y-%m-%d")
        key = f"{location}:{date}"
        
        print(f"[FORECAST] 🌤️  Weather Agent get_weather() called: location={location}, date={date}, user_id={user_id or 'anonymous'}")
        
        # Always fetch fresh weather data (skip cache to see AI/API in action)
        print(f"[FORECAST] 🔄 Skipping cache: forcing fresh weather fetch for every request")
        wp = None  # Force fresh fetch
        
        # Try to fetch from Weather API
        weather_data = self._fetch_weather_api(location, date)
        
        # If API failed and AI is enabled, try AI prediction
        if not weather_data and self._enable_ai_enhancement:
            print(f"[FORECAST] ⚠️  Weather API unavailable, trying AI prediction...")
            weather_data = self._ai_enhance_weather(location, date)
        
        # If still no data, use defaults
        if not weather_data:
            weather_data = self._get_default_weather(location, date)
            weather_data["source"] = "default"
            print(f"[FORECAST] ⚠️  Using DEFAULT weather (no API, no AI): {location} on {date}")
        else:
            source = weather_data.get("source", "unknown")
            if source.startswith("ai_"):
                print(f"[FORECAST] ✅ Weather source: {source.upper()} (AI-generated)")
            elif source.startswith("openweathermap"):
                print(f"[FORECAST] ✅ Weather source: {source.upper()} (API)")
            else:
                print(f"[FORECAST] Weather source: {source}")
        
        # Cache the result in database (store user_id for cache validation)
        payload = {
            "temp_min": weather_data["temp_min"],
            "temp_max": weather_data["temp_max"],
            "rain_prob": weather_data["rain_prob"],
            "wind": weather_data["wind"],
            "source": weather_data.get("source", "unknown"),
            "user_id": user_id or "anonymous"  # Store user_id in cache payload
        }
        
        # Always update existing record or create new one (even though we skip cache)
        wp = WeatherProfile.query.filter_by(key=key).first()
        if wp:
            # Update existing record
            wp.payload = payload
            wp.created_at = dt.datetime.utcnow()  # Update timestamp
        else:
            # Create new record
            wp = WeatherProfile(key=key, payload=payload)
            db.session.add(wp)
        
        try:
            db.session.commit()
            if self._debug_on:
                print(f"[FORECAST] ✅ Cached weather data in database: {key} (user_id={user_id or 'anonymous'})")
        except Exception as e:
            db.session.rollback()
            if self._debug_on:
                print(f"[FORECAST] ⚠️  Failed to cache weather data: {e}")
        
        if self._debug_on:
            print(f"[FORECAST] Weather for {key}: {payload}")
        
        return Weather(
            payload["temp_min"],
            payload["temp_max"],
            payload["rain_prob"],
            payload["wind"]
        )
