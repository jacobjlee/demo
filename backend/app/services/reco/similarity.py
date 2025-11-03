def temp_band(t):
    if t is None: return "na"
    if t < 10: return "<10"
    if t < 15: return "10-15"
    if t < 25: return "15-25"
    return ">=25"

def ctx_bucket(mode, ctx, weather):
    loc = (getattr(ctx, "location", None) or "na").lower()
    band = temp_band(getattr(weather, "temp_min", None))
    rain = "rainy" if getattr(weather, "rain", 0) else "dry"
    acts = "-".join(sorted((getattr(ctx, "activities", None) or [])[:2])) or "na"
    return f"{mode}|{loc}|{band}|{rain}|{acts}"
