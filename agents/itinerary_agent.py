"""Build a detailed day-wise itinerary from all gathered data."""
import json
from langchain_core.messages import SystemMessage, HumanMessage
from state.trip_state import TripPlannerState
from agents.base_agent import get_llm

SYSTEM_PROMPT = """You are the Itinerary Builder Agent. Create a detailed day-wise trip itinerary.

Return a JSON with:
{
  "trip_title": "string",
  "days": [
    {
      "day": 1,
      "date": "YYYY-MM-DD",
      "theme": "string",
      "morning": ["activity1", "activity2"],
      "afternoon": ["activity1", "activity2"],
      "evening": ["activity1", "activity2"],
      "meals": {"breakfast": "...", "lunch": "...", "dinner": "..."},
      "transport": "how to get around this day",
      "estimated_cost": float,
      "notes": "tips for this day"
    }
  ],
  "highlights": ["top 5 highlights of the whole trip"],
  "tips": ["general travel tips"],
  "packing_list": ["item1", "item2", ...]
}

Return ONLY valid JSON.
"""


def itinerary_node(state: TripPlannerState) -> TripPlannerState:
    prefs = state.get("trip_preferences", {})

    context = {
        "preferences": prefs,
        "weather_data": state.get("weather_data", {}),
        "hotel": state.get("hotel_data", {}).get("recommended", {}),
        "transport": state.get("transport_data", {}),
        "places": state.get("places_data", {}),
        "budget_summary": state.get("budget_summary", {}),
        "past_trips": state.get("user_profile", {}).get("past_trips", []),
    }

    llm = get_llm(temperature=0.5)
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Build a {prefs.get('duration_days', 5)}-day itinerary:\n{json.dumps(context, indent=2)}"),
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        itinerary = json.loads(raw)
    except json.JSONDecodeError:
        itinerary = {
            "trip_title": f"{prefs.get('duration_days', 5)}-Day {prefs.get('destination', 'Trip')} Itinerary",
            "days": [],
            "highlights": ["Beautiful beaches", "Local cuisine", "Cultural experiences"],
            "tips": ["Carry sunscreen", "Stay hydrated", "Keep emergency numbers handy"],
            "packing_list": ["Clothes", "Toiletries", "Documents", "Cash", "Power bank"],
        }

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("itinerary_agent")

    return {
        **state,
        "itinerary": itinerary,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
