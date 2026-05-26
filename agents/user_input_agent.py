"""Collect and validate user trip requirements."""
import json
import logging
from langchain_core.messages import SystemMessage, HumanMessage
from state.trip_state import TripPlannerState
from agents.base_agent import get_llm
from guardrails.guardrail_manager import guardrail_manager

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the User Input Agent for a Trip Planner.

Given a raw user query, extract structured trip preferences and return them as JSON.

Required fields to extract (use null if not mentioned):
- source: departure city
- destination: destination city
- start_date: YYYY-MM-DD
- end_date: YYYY-MM-DD
- duration_days: integer
- budget_inr: total budget in INR (integer)
- num_travelers: integer
- travel_type: "solo" | "couple" | "family" | "business"
- hotel_preference: "budget" | "mid-range" | "luxury"
- food_preference: "veg" | "non-veg" | "vegan" | "any"
- transport_preference: "flight" | "train" | "car" | "any"
- places_of_interest: list of strings
- luxury_vs_budget: "luxury" | "budget" | "balanced"
- special_requests: string

Return ONLY a valid JSON object. No extra text.
"""


def user_input_node(state: TripPlannerState) -> TripPlannerState:
    messages_history = state.get("messages", [])
    if not messages_history:
        return state

    last_user_msg = next(
        (m["content"] for m in reversed(messages_history) if m["role"] == "user"),
        "",
    )

    # ── Input guardrail: raw query ────────────────────────────────────────────
    raw_check = guardrail_manager.check_raw_query(last_user_msg)
    if not raw_check.passed:
        error_msgs = raw_check.error_messages()
        logger.warning("Input guardrail blocked query: %s", error_msgs)
        errors = list(state.get("errors", []))
        errors.append({"agent": "user_input_agent", "guardrail": "input", "issues": error_msgs})
        decision = state.get("orchestrator_decision", {})
        return {
            **state,
            "errors": errors,
            "orchestrator_decision": {
                **decision,
                "next_agent": "END",
                "status": "failed",
                "reason": f"Input blocked by guardrail: {'; '.join(error_msgs)}",
            },
        }

    llm = get_llm()
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"User query: {last_user_msg}"),
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        prefs = json.loads(raw)
    except json.JSONDecodeError:
        prefs = state.get("trip_preferences", {})

    # ── Input guardrail: structured preferences ───────────────────────────────
    prefs_check = guardrail_manager.check_trip_preferences(prefs)
    errors = list(state.get("errors", []))
    if prefs_check.warnings():
        logger.warning(
            "Preference guardrail warnings: %s", prefs_check.warning_messages()
        )
        errors.append({
            "agent": "user_input_agent",
            "guardrail": "preferences",
            "warnings": prefs_check.warning_messages(),
        })
    if not prefs_check.passed:
        errors.append({
            "agent": "user_input_agent",
            "guardrail": "preferences",
            "issues": prefs_check.error_messages(),
        })

    # ── Agent schema guardrail ────────────────────────────────────────────────
    schema_check = guardrail_manager.check_agent_schema("user_input_agent", prefs)
    if schema_check.warnings():
        errors.append({
            "agent": "user_input_agent",
            "guardrail": "schema",
            "warnings": schema_check.warning_messages(),
        })

    # Mark agent done
    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("user_input_agent")

    return {
        **state,
        "trip_preferences": prefs,
        "errors": errors,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
