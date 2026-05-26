"""Estimate total trip cost and optimize for the user's budget."""
import json
from tools.calculator_tool import calculate_trip_budget, check_budget_feasibility
from state.trip_state import TripPlannerState
from agents.base_agent import get_llm
from langchain_core.messages import SystemMessage, HumanMessage

SYSTEM_PROMPT = """You are the Budget Optimization Agent. Analyze the trip costs and provide:

Return a JSON with:
- transport_cost: float
- hotel_cost: float
- food_cost: float
- activities_cost: float
- misc_cost: float
- total_estimated: float
- remaining: float
- within_budget: bool
- savings_tips: list of strings
- budget_breakdown_pct: {transport: %, hotel: %, food: %, activities: %, misc: %}

Return ONLY valid JSON.
"""


def budget_node(state: TripPlannerState) -> TripPlannerState:
    prefs = state.get("trip_preferences", {})
    total_budget = float(prefs.get("budget_inr", 30000))
    num_travelers = int(prefs.get("num_travelers", 2))
    days = int(prefs.get("duration_days", 5))

    transport_cost = float(state.get("transport_data", {}).get("total_cost", 9000))
    hotel_cost = float(state.get("hotel_data", {}).get("total_cost", 12500))

    food_per_day = 800.0 if prefs.get("food_preference") == "veg" else 1200.0
    activities_per_day = 600.0

    calc_result = calculate_trip_budget.invoke({
        "transport_cost": transport_cost,
        "hotel_cost_per_night": hotel_cost / max(days, 1),
        "num_nights": days,
        "food_per_day": food_per_day,
        "num_days": days,
        "activities_per_day": activities_per_day,
        "num_travelers": num_travelers,
    })

    feasibility = check_budget_feasibility.invoke({
        "total_budget": total_budget,
        "estimated_cost": calc_result["total_estimated"],
    })

    llm = get_llm()
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Budget: ₹{total_budget}, Travelers: {num_travelers}, Days: {days}\n"
            f"Calculation result: {json.dumps(calc_result)}\n"
            f"Feasibility: {json.dumps(feasibility)}\n"
            f"Luxury preference: {prefs.get('luxury_vs_budget', 'balanced')}"
        )),
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        budget_summary = json.loads(raw)
    except json.JSONDecodeError:
        budget_summary = {**calc_result, **feasibility}

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("budget_agent")

    return {
        **state,
        "budget_summary": budget_summary,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
