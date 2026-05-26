from typing import TypedDict, Optional, List, Dict, Any, Literal
from dataclasses import dataclass, field


class UserProfile(TypedDict, total=False):
    name: str
    email: str
    past_trips: List[Dict]
    preferences: Dict[str, Any]


class TripPreferences(TypedDict, total=False):
    source: str
    destination: str
    start_date: str
    end_date: str
    duration_days: int
    budget_inr: float
    num_travelers: int
    travel_type: Literal["solo", "couple", "family", "business"]
    hotel_preference: str          # budget / mid-range / luxury
    food_preference: str           # veg / non-veg / vegan
    transport_preference: str      # flight / train / car / any
    places_of_interest: List[str]
    luxury_vs_budget: Literal["luxury", "budget", "balanced"]
    special_requests: str


class WeatherData(TypedDict, total=False):
    destination: str
    forecast: List[Dict]           # [{date, temp_min, temp_max, description}]
    alerts: List[str]
    best_time_to_visit: str
    packing_suggestions: List[str]


class HotelData(TypedDict, total=False):
    options: List[Dict]            # [{name, stars, price_per_night, amenities, location}]
    recommended: Dict
    total_cost: float
    within_budget: bool


class FlightInfo(TypedDict, total=False):
    outbound: List[Dict]           # [{airline, departure, arrival, price, duration}]
    return_: List[Dict]
    recommended: Dict
    total_cost: float


class TransportData(TypedDict, total=False):
    flights: FlightInfo
    trains: List[Dict]
    local_transport: List[Dict]
    route_map_url: str
    total_cost: float


class PlaceInfo(TypedDict, total=False):
    name: str
    category: str
    rating: float
    description: str
    entry_fee: float
    timings: str
    best_time: str


class PlacesData(TypedDict, total=False):
    attractions: List[PlaceInfo]
    restaurants: List[Dict]
    hidden_gems: List[Dict]
    nightlife: List[Dict]


class BudgetSummary(TypedDict, total=False):
    total_budget: float
    transport_cost: float
    hotel_cost: float
    food_cost: float
    activities_cost: float
    misc_cost: float
    total_estimated: float
    remaining: float
    within_budget: bool
    savings_tips: List[str]


class DayPlan(TypedDict, total=False):
    day: int
    date: str
    morning: List[str]
    afternoon: List[str]
    evening: List[str]
    meals: Dict[str, str]
    transport: str
    estimated_cost: float
    notes: str


class Itinerary(TypedDict, total=False):
    trip_title: str
    days: List[DayPlan]
    highlights: List[str]
    tips: List[str]


class ReviewStatus(TypedDict, total=False):
    passed: bool
    issues: List[str]
    score: int                     # 0-100
    feedback: str


class PDFStatus(TypedDict, total=False):
    generated: bool
    file_path: str
    file_name: str


class OrchestratorDecision(TypedDict, total=False):
    next_agent: str
    reason: str
    retry_agent: Optional[str]
    retry_count: int
    status: Literal["planning", "executing", "reviewing", "complete", "failed"]
    completed_agents: List[str]
    failed_agents: List[str]
    parallel_agents: List[str]


# ── Master State ──────────────────────────────────────────────────────────────

class TripPlannerState(TypedDict, total=False):
    # Core data
    user_profile: UserProfile
    trip_preferences: TripPreferences

    # Agent outputs
    weather_data: WeatherData
    hotel_data: HotelData
    transport_data: TransportData
    places_data: PlacesData
    budget_summary: BudgetSummary
    itinerary: Itinerary

    # Control flow
    review_status: ReviewStatus
    pdf_status: PDFStatus
    orchestrator_decision: OrchestratorDecision

    # System fields
    messages: List[Dict]           # conversation history
    errors: List[str]
    iteration_count: int
    final_output: str
