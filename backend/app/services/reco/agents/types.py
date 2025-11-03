from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class RecoContext:
    location: str
    date: str
    mode: str = "daily"
    activities: List[str] = field(default_factory=list)
    budget: Optional[float] = None
    duration_days: int = 1
    user_preferences: Optional[str] = None  # User custom text input for outfit preferences

@dataclass
class Weather:
    temp_min: float
    temp_max: float
    rain_prob: float
    wind: float

@dataclass
class CandidateItem:
    name: str
    category: str
    color: Optional[str]
    price: float
    sku: Optional[str] = None

@dataclass
class CandidateOutfit:
    items: List[CandidateItem]
    price: float

@dataclass
class Violation:
    code: str
    message: str
    item: Optional[str] = None
