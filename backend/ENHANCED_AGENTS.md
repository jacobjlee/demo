# Enhanced Agents Configuration Guide

This document describes the enhanced AI-powered agents for weather forecasting and packing optimization.

## Overview

Two agents have been enhanced with AI capabilities:

1. **ForecastReasoningAgent** - Now supports real weather API integration and AI-powered weather prediction
2. **PackingOptimizerAgent** - Now uses AI to optimize packing lists considering item reuse, weather, and travel context

## Configuration

### Environment Variables

Add the following to your `backend/.env` file:

```bash
# Weather API Configuration (Optional but recommended)
# Get free API key from https://openweathermap.org/api
WEATHER_API_KEY=your_openweathermap_api_key_here

# Enable/disable AI enhancement for weather (default: true)
WEATHER_AI_ENHANCED=true

# Enable/disable AI optimization for packing (default: true)
PACKING_AI_ENHANCED=true

# Debug mode (optional, for development)
AGENT_DEBUG=true
```

### Getting OpenWeatherMap API Key (Free)

1. Visit: https://openweathermap.org/api
2. Sign up for a free account
3. Navigate to API Keys section
4. Copy your API key
5. Add it to your `.env` file as `WEATHER_API_KEY`

**Note**: Free tier includes:
- Current weather data
- 5-day/3-hour forecast
- 1,000 API calls/day
- 60 calls/minute

## ForecastReasoningAgent

### Features

- **Real Weather API Integration**: Fetches live weather data from OpenWeatherMap
- **AI-Powered Prediction**: Uses AI for locations/dates beyond API coverage (5+ days)
- **Smart Caching**: Caches weather data in database (6-hour refresh for today's weather)
- **Fallback Strategy**: Defaults to season-based values if API and AI both fail

### How It Works

1. **Database Cache Check**: First checks if weather data exists in cache
2. **Weather API**: If cache miss or stale, fetches from OpenWeatherMap
   - Current weather for today
   - 5-day forecast for future dates
3. **AI Prediction**: If API unavailable or date > 5 days, uses AI to predict based on:
   - Location's climate zone
   - Seasonal patterns
   - Historical averages
4. **Default Fallback**: Season-based defaults if all else fails

### Priority Order

```
Database Cache (if recent) 
  → OpenWeatherMap API (if configured)
    → AI Prediction (if enabled)
      → Default Values (season-based)
```

### Example Usage

```python
from app.services.reco.agents.forecast import ForecastReasoningAgent
from app.services.reco.agents.types import RecoContext

agent = ForecastReasoningAgent()
ctx = RecoContext(location="Sydney", date="2024-12-25", mode="daily")
weather = agent.get_weather(ctx)

print(f"Temperature: {weather.temp_min}°C - {weather.temp_max}°C")
print(f"Rain probability: {weather.rain_prob * 100}%")
```

## PackingOptimizerAgent

### Features

- **AI-Powered Optimization**: Considers multiple factors for smart packing:
  - Item reuse across multiple days
  - Weather conditions (temperature, rain)
  - Travel duration
  - Activities planned
  - Minimizes total items while maintaining variety
- **Fallback Mode**: Simple counter-based packing if AI unavailable

### How It Works

1. **AI Optimization** (if enabled):
   - Analyzes all recommended outfits
   - Identifies reusable items (tops, bottoms can often be reused 2-3 times)
   - Adjusts quantities based on weather (e.g., fewer outerwear if warm)
   - Considers activities (e.g., more formal items for business travel)
   - Provides reasoning for each quantity

2. **Simple Fallback**:
   - Basic counter: counts items across outfits
   - Limits quantity to trip duration

### Example Usage

```python
from app.services.reco.agents.packing import PackingOptimizerAgent
from app.services.reco.agents.types import RecoContext, Weather, CandidateOutfit

agent = PackingOptimizerAgent()
ctx = RecoContext(location="Sydney", date="2024-12-25", mode="travel", duration_days=5)
weather = Weather(temp_min=15.0, temp_max=25.0, rain_prob=0.2, wind=10.0)

# outfits is a list of CandidateOutfit objects
packing_list = agent.build(outfits, ctx, weather)

for item in packing_list:
    print(f"{item['name']}: {item['qty']} ({item.get('reason', 'N/A')})")
```

### Example Output

```json
[
  {
    "name": "Cotton T-Shirt",
    "qty": 3,
    "reason": "Can be reused 2-3 times across 5 days"
  },
  {
    "name": "Jeans",
    "qty": 2,
    "reason": "Reusable, one can last 2-3 days"
  },
  {
    "name": "Rain Jacket",
    "qty": 1,
    "reason": "Low rain probability (20%), only need one"
  }
]
```

## Troubleshooting

### Weather API Not Working

1. **Check API Key**: Verify `WEATHER_API_KEY` is set correctly in `.env`
2. **Check API Limits**: Free tier has 1,000 calls/day limit
3. **Check Location Format**: Use city name (e.g., "Sydney") or "City,Country"
4. **Fallback**: System will automatically use AI prediction or defaults

### AI Not Working

1. **Check LLM Configuration**: Ensure `LLM_API_KEY` or `OPENAI_API_KEY` is configured
2. **Check Environment Variables**: 
   - `WEATHER_AI_ENHANCED=true` for weather AI
   - `PACKING_AI_ENHANCED=true` for packing AI
3. **Fallback**: Both agents have fallback modes that work without AI

### Debug Mode

Enable debug logging by setting:
```bash
AGENT_DEBUG=true
```

This will print detailed logs about:
- Which data source was used (API/AI/default)
- API calls and responses
- AI reasoning (for packing optimization)
- Cache hits/misses

## Cost Considerations

### Weather API (OpenWeatherMap)
- **Free Tier**: 1,000 calls/day (sufficient for most use cases)
- **Paid Tiers**: Starting at $40/month for higher limits

### AI API Costs
- Weather AI: Only used when API unavailable or date > 5 days
- Packing AI: Used for each travel mode recommendation
- Typical cost: ~$0.01-0.03 per recommendation (depending on LLM provider)

## Performance Notes

- **Caching**: Weather data is cached in database to minimize API calls
- **API Timeout**: 5 seconds for weather API calls
- **LLM Timeout**: 8 seconds (configurable via `LLM_TIMEOUT_S`)
- **Graceful Degradation**: All features work even if API/AI unavailable

## Migration from Old Version

No breaking changes! The agents are backward compatible:

- Old code continues to work
- New features activate when environment variables are set
- Default behavior matches previous implementation if no API keys provided

## Testing

To test the enhanced agents:

```bash
# Set environment variables
export WEATHER_API_KEY=your_key
export WEATHER_AI_ENHANCED=true
export PACKING_AI_ENHANCED=true
export AGENT_DEBUG=true

# Run backend
cd backend
pdm run python wsgi.py

# Make a recommendation request with travel mode
# Check logs for [FORECAST] and [PACKING] messages
```

## Future Enhancements

Possible improvements:
- Support for multiple weather APIs (fallback options)
- Historical weather pattern learning
- Personalized packing preferences
- Integration with travel planning services

