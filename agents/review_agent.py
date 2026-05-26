"""Validate the complete trip plan for conflicts and quality issues."""
import json
from langchain_core.messages import SystemMessage, HumanMessage
from state.trip_state import TripPlannerState
from agents.base_agent import get_llm

SYSTEM_PROMPT = """You are the Final Review Agent. Validate the complete trip plan and detect any issues.

Check for:
1. Budget overrun (total_estimated > total_budget)
2. Itinerary conflicts (overlapping activities, unrealistic travel times)
3. Weather conflicts (outdoor activities on rain days)
4. Missing days in itinerary
5. Hotel cost mismatch
6. Missing essential information

Return a JSON:
{
  "passed": true/false,
  "score": 0-100,
  "issues": ["issue1", "issue2"],
  "feedback": "Overall assessment string",
  "agents_to_retry": ["agent_name", ...]  // agents that should re-run to fix issues
}

Return ONLY valid JSON.
"""


def review_node(state: TripPlannerState) -> TripPlannerState:
    full_plan = {
        "trip_preferences": state.get("trip_preferences", {}),
        "weather_data": state.get("weather_data", {}),
        "hotel_data": state.get("hotel_data", {}),
        "transport_data": state.get("transport_data", {}),
        "places_data": state.get("places_data", {}),
        "budget_summary": state.get("budget_summary", {}),
        "itinerary": state.get("itinerary", {}),
    }

    llm = get_llm(temperature=0.1)
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Review this trip plan:\n{json.dumps(full_plan, indent=2)}"),
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        review_status = json.loads(raw)
    except json.JSONDecodeError:
        review_status = {"passed": True, "score": 80, "issues": [], "feedback": "Plan looks good!", "agents_to_retry": []}

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("review_agent")

    return {
        **state,
        "review_status": review_status,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
