"""Discover tourist attractions, restaurants, and local experiences."""
import json
from tools.places_tool import get_tourist_attractions
from state.trip_state import TripPlannerState
from agents.base_agent import get_llm
from langchain_core.messages import SystemMessage, HumanMessage

SYSTEM_PROMPT = """You are the Places Explorer Agent. Curate the best places to visit based on user interests and weather.

Return a JSON with:
- attractions: list of top sights [{name, category, rating, entry_fee, timings, best_time, description}]
- restaurants: list of top restaurants [{name, cuisine, avg_cost, rating, specialty}]
- hidden_gems: list of off-beat spots
- nightlife: list of evening/night activities
- day_wise_highlights: {day_1: [...], day_2: [...], ...}

Return ONLY valid JSON.
"""


def places_node(state: TripPlannerState) -> TripPlannerState:
    prefs = state.get("trip_preferences", {})
    destination = prefs.get("destination", "Goa")
    interests = prefs.get("places_of_interest", [])
    weather_alerts = state.get("weather_data", {}).get("alerts", [])
    days = prefs.get("duration_days", 5)

    raw_places = get_tourist_attractions.invoke({"city": destination, "interests": interests})

    llm = get_llm()
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Destination: {destination}, {days} days\n"
            f"Travel type: {prefs.get('travel_type', 'couple')}\n"
            f"Interests: {interests}\n"
            f"Food preference: {prefs.get('food_preference', 'any')}\n"
            f"Weather alerts: {weather_alerts}\n"
            f"Raw places data: {json.dumps(raw_places)}"
        )),
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        places_data = json.loads(raw)
    except json.JSONDecodeError:
        places_data = {
            "attractions": raw_places.get("attractions", []),
            "restaurants": raw_places.get("restaurants", []),
            "hidden_gems": [],
            "nightlife": [],
        }

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("places_agent")

    return {
        **state,
        "places_data": places_data,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
