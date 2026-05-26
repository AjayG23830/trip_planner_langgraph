"""Find and recommend hotels within the user's budget."""
import json
from tools.hotel_tool import search_hotels
from state.trip_state import TripPlannerState
from agents.base_agent import get_llm
from langchain_core.messages import SystemMessage, HumanMessage

SYSTEM_PROMPT = """You are the Hotel Agent for a trip planner. Analyse the available hotel options and recommend the best fit.

Return a JSON with:
- options: list of hotel objects
- recommended: the single best hotel dict
- total_cost: float (recommended hotel * num_nights)
- within_budget: bool
- hotel_tips: list of strings

Return ONLY valid JSON.
"""


def hotel_node(state: TripPlannerState) -> TripPlannerState:
    prefs = state.get("trip_preferences", {})
    destination = prefs.get("destination", "Goa")
    start_date = prefs.get("start_date", "2026-06-01")
    end_date = prefs.get("end_date", "2026-06-06")
    num_travelers = prefs.get("num_travelers", 2)
    preference = prefs.get("hotel_preference", "mid-range")
    budget = prefs.get("budget_inr", 30000)
    nights = prefs.get("duration_days", 5)

    raw_hotels = search_hotels.invoke({"city": destination, "checkin": start_date, "checkout": end_date, "guests": num_travelers, "preference": preference})

    llm = get_llm()
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Destination: {destination}, {nights} nights, {num_travelers} guests\n"
            f"Total budget: ₹{budget}, Hotel preference: {preference}\n"
            f"Hotel options: {json.dumps(raw_hotels)}"
        )),
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        hotel_data = json.loads(raw)
    except json.JSONDecodeError:
        hotels = raw_hotels.get("hotels", [{}])
        recommended = hotels[0] if hotels else {}
        total = recommended.get("price_per_night", 2500) * nights
        hotel_data = {
            "options": hotels,
            "recommended": recommended,
            "total_cost": total,
            "within_budget": total < budget * 0.4,
            "hotel_tips": ["Book directly on hotel website for best rates", "Check cancellation policy"],
        }

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("hotel_agent")

    return {
        **state,
        "hotel_data": hotel_data,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
