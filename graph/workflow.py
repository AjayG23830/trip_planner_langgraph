"""
LangGraph StateGraph definition for the Multi-Agent Trip Planner.

Flow:
  START
  → orchestrator (decision hub)
  → user_input_agent | memory_agent | weather_agent | transport_agent
    | hotel_agent | places_agent | budget_agent | itinerary_agent
    | review_agent | memory_update_agent | pdf_agent
  → back to orchestrator after each specialist
  → END when orchestrator decides

All specialist nodes loop back to the orchestrator so it can decide the next step,
handle retries, and do final validation before triggering PDF generation.
"""

from langgraph.graph import StateGraph, END
from state.trip_state import TripPlannerState
from agents import (
    orchestrator_node, route_after_orchestrator,
    user_input_node, memory_node, memory_update_node,
    weather_node, transport_node, hotel_node, places_node,
    budget_node, itinerary_node, review_node, pdf_node,
)


def _back_to_orchestrator(state: TripPlannerState) -> str:
    return "orchestrator"


def build_graph() -> StateGraph:
    g = StateGraph(TripPlannerState)

    # ── Register nodes ────────────────────────────────────────────────────────
    g.add_node("orchestrator", orchestrator_node)
    g.add_node("user_input_agent", user_input_node)
    g.add_node("memory_agent", memory_node)
    g.add_node("memory_update_agent", memory_update_node)
    g.add_node("weather_agent", weather_node)
    g.add_node("transport_agent", transport_node)
    g.add_node("hotel_agent", hotel_node)
    g.add_node("places_agent", places_node)
    g.add_node("budget_agent", budget_node)
    g.add_node("itinerary_agent", itinerary_node)
    g.add_node("review_agent", review_node)
    g.add_node("pdf_agent", pdf_node)

    # ── Entry point ───────────────────────────────────────────────────────────
    g.set_entry_point("orchestrator")

    # ── Orchestrator routes to any specialist ─────────────────────────────────
    g.add_conditional_edges(
        "orchestrator",
        route_after_orchestrator,
        {
            "user_input_agent": "user_input_agent",
            "memory_agent": "memory_agent",
            "memory_update_agent": "memory_update_agent",
            "weather_agent": "weather_agent",
            "transport_agent": "transport_agent",
            "hotel_agent": "hotel_agent",
            "places_agent": "places_agent",
            "budget_agent": "budget_agent",
            "itinerary_agent": "itinerary_agent",
            "review_agent": "review_agent",
            "pdf_agent": "pdf_agent",
            "END": END,
        },
    )

    # ── Every specialist loops back to the orchestrator ───────────────────────
    for node in [
        "user_input_agent", "memory_agent", "memory_update_agent",
        "weather_agent", "transport_agent", "hotel_agent",
        "places_agent", "budget_agent", "itinerary_agent",
        "review_agent", "pdf_agent",
    ]:
        g.add_edge(node, "orchestrator")

    return g


def compile_graph():
    return build_graph().compile()
