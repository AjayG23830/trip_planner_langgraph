"""
Orchestrator Agent — the brain of the Multi-Agent Trip Planner.

Responsibilities:
  1. Understand the user's goal and identify information gaps
  2. Decide which specialized agent to invoke next (or in parallel)
  3. Detect and resolve conflicts (budget overrun, weather clash, etc.)
  4. Trigger retries for failed agents
  5. Approve the final itinerary and trigger PDF generation
"""

import json
import logging
from typing import Literal
from langchain_core.messages import SystemMessage, HumanMessage
from state.trip_state import TripPlannerState, OrchestratorDecision
from agents.base_agent import get_llm
from guardrails.guardrail_manager import guardrail_manager

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the Orchestrator Agent for an AI-powered Multi-Agent Trip Planner.

Your role is to manage the entire trip-planning workflow by deciding which agent should run next.

Available agents:
- user_input_agent   : Collect / clarify user trip requirements
- memory_agent       : Retrieve past preferences from vector store
- weather_agent      : Fetch weather forecast
- transport_agent    : Find flights, trains, local transport
- hotel_agent        : Find hotels within budget
- places_agent       : Discover tourist attractions & restaurants
- budget_agent       : Estimate costs and check feasibility
- itinerary_agent    : Build day-wise itinerary
- review_agent       : Validate plan for conflicts or errors
- pdf_agent          : Generate final downloadable PDF report
- END                : All done — output the final plan

Conflict Resolution Rules:
- If budget_summary.within_budget == False  → re-run budget_agent or hotel_agent
- If weather_data has heavy-rain alerts     → re-run places_agent to adjust
- If transport_data.flights is empty        → retry transport_agent (max 3 times)
- If review_agent finds issues              → re-run the flagged agent

Return ONLY a valid JSON object with these keys:
{
  "next_agent": "<agent_name_or_END>",
  "reason": "<one line explanation>",
  "parallel_agents": ["<agent>", ...],   // optional — agents to run concurrently
  "retry_agent": "<agent_or_null>",
  "status": "planning|executing|reviewing|complete|failed"
}
"""


def orchestrator_node(state: TripPlannerState) -> TripPlannerState:
    llm = get_llm(temperature=0.1)
    decision: OrchestratorDecision = state.get("orchestrator_decision", {})
    completed = decision.get("completed_agents", [])
    failed = decision.get("failed_agents", [])
    retry_count = decision.get("retry_count", 0)
    iteration = state.get("iteration_count", 0)

    # Guard against infinite loops (each iteration = ~2 graph steps, so keep well below recursion_limit/2)
    if iteration >= 15:
        return {**state, "orchestrator_decision": {**decision, "next_agent": "END", "status": "complete", "reason": "Max iterations reached"}}

    # Build context summary for the LLM
    context = {
        "trip_preferences": state.get("trip_preferences", {}),
        "completed_agents": completed,
        "failed_agents": failed,
        "retry_count": retry_count,
        "has_weather": bool(state.get("weather_data")),
        "has_transport": bool(state.get("transport_data")),
        "has_hotels": bool(state.get("hotel_data")),
        "has_places": bool(state.get("places_data")),
        "has_budget": bool(state.get("budget_summary")),
        "has_itinerary": bool(state.get("itinerary")),
        "review_passed": state.get("review_status", {}).get("passed"),
        "budget_ok": state.get("budget_summary", {}).get("within_budget"),
        "weather_alerts": state.get("weather_data", {}).get("alerts", []),
        "errors": state.get("errors", []),
    }

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Current state:\n{json.dumps(context, indent=2)}\n\nWhat should be the next step?"),
    ]

    response = llm.invoke(messages)
    raw = response.content.strip()

    # Extract JSON from markdown code block if present
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {"next_agent": _fallback_next(completed), "reason": "JSON parse error — fallback routing", "status": "executing"}

    next_agent = parsed.get("next_agent", "END")

    # ── Output guardrails: run before finalising as END ───────────────────────
    errors = list(state.get("errors", []))
    if next_agent == "END":
        plan_check = guardrail_manager.check_final_plan(state)
        weather_check = guardrail_manager.check_weather_conflicts(state)

        guardrail_issues = [
            v.message for v in (plan_check.violations + weather_check.violations)
            if v.severity == "error"
        ]
        guardrail_warnings = [
            v.message for v in (plan_check.violations + weather_check.violations)
            if v.severity == "warning"
        ]

        if guardrail_warnings:
            errors.append({"agent": "orchestrator", "guardrail": "output_warnings", "warnings": guardrail_warnings})

        if guardrail_issues:
            logger.error("Output guardrail blocked END: %s", guardrail_issues)
            errors.append({"agent": "orchestrator", "guardrail": "output_errors", "issues": guardrail_issues})
            # Demote END to a retry of review_agent so conflicts get resolved
            next_agent = "review_agent"
            parsed["reason"] = f"Output guardrail failure — re-running review: {'; '.join(guardrail_issues)}"
            parsed["status"] = "reviewing"

    new_decision: OrchestratorDecision = {
        **decision,
        "next_agent": next_agent,
        "reason": parsed.get("reason", ""),
        "parallel_agents": parsed.get("parallel_agents", []),
        "retry_agent": parsed.get("retry_agent"),
        "status": parsed.get("status", "executing"),
        "completed_agents": completed,
        "failed_agents": failed,
        "retry_count": retry_count,
    }

    return {
        **state,
        "errors": errors,
        "orchestrator_decision": new_decision,
        "iteration_count": iteration + 1,
    }


def _fallback_next(completed: list) -> str:
    """Simple sequential fallback if orchestrator LLM fails."""
    pipeline = [
        "user_input_agent", "memory_agent", "weather_agent",
        "transport_agent", "hotel_agent", "places_agent",
        "budget_agent", "itinerary_agent", "review_agent", "pdf_agent",
    ]
    for step in pipeline:
        if step not in completed:
            return step
    return "END"


def route_after_orchestrator(state: TripPlannerState) -> str:
    """Conditional edge: tells the graph which node to visit next."""
    decision = state.get("orchestrator_decision", {})
    return decision.get("next_agent", "END")
