"""Find flights, trains, and local transport options."""
import json
from tools.flight_tool import search_flights
from state.trip_state import TripPlannerState
from agents.base_agent import get_llm
from langchain_core.messages import SystemMessage, HumanMessage

SYSTEM_PROMPT = """You are the Transport Agent. Given flight options and trip details, recommend the best transport plan.

Return a JSON with:
- flights: {outbound: [...], return: [...], recommended: {...}, total_cost: float}
- local_transport: [{type, description, estimated_cost}]
- total_cost: float
- transport_tips: list of strings

Return ONLY valid JSON.
"""


def transport_node(state: TripPlannerState) -> TripPlannerState:
    prefs = state.get("trip_preferences", {})
    source = prefs.get("source", "Bangalore")
    destination = prefs.get("destination", "Goa")
    start_date = prefs.get("start_date", "2026-06-01")
    end_date = prefs.get("end_date", "2026-06-06")
    num_travelers = prefs.get("num_travelers", 2)

    outbound = search_flights.invoke({"origin": source, "destination": destination, "date": start_date, "adults": num_travelers})
    return_flights = search_flights.invoke({"origin": destination, "destination": source, "date": end_date, "adults": num_travelers})

    llm = get_llm()
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Trip: {source} → {destination} ({start_date} to {end_date}), {num_travelers} travelers.\n"
            f"Transport preference: {prefs.get('transport_preference', 'any')}\n"
            f"Budget: ₹{prefs.get('budget_inr', 30000)}\n"
            f"Outbound flights: {json.dumps(outbound)}\n"
            f"Return flights: {json.dumps(return_flights)}"
        )),
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        transport_data = json.loads(raw)
    except json.JSONDecodeError:
        first_out = outbound.get("flights", [{}])[0]
        first_ret = return_flights.get("flights", [{}])[0]
        cost = (first_out.get("price_inr", 4500) + first_ret.get("price_inr", 4500))
        transport_data = {
            "flights": {"outbound": outbound.get("flights", []), "return": return_flights.get("flights", []), "recommended": first_out, "total_cost": cost},
            "local_transport": [{"type": "Taxi/Auto", "description": "Local rickshaws and app-cabs", "estimated_cost": 1500}],
            "total_cost": cost + 1500,
            "transport_tips": ["Book flights at least 2 weeks early", "Use OLA/Uber for local travel"],
        }

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("transport_agent")

    return {
        **state,
        "transport_data": transport_data,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
