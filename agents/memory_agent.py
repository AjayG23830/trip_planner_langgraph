"""Retrieve past trip preferences from the vector store."""
from memory.vector_memory import TripMemoryStore
from state.trip_state import TripPlannerState

_store = TripMemoryStore()


def memory_node(state: TripPlannerState) -> TripPlannerState:
    prefs = state.get("trip_preferences", {})
    destination = prefs.get("destination", "")
    travel_type = prefs.get("travel_type", "")

    query = f"{travel_type} trip to {destination}"
    past_trips = _store.get_similar_trips(query, k=3)

    user_profile = state.get("user_profile", {})
    if past_trips:
        user_profile = {**user_profile, "past_trips": past_trips}

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("memory_agent")

    return {
        **state,
        "user_profile": user_profile,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }


def memory_update_node(state: TripPlannerState) -> TripPlannerState:
    """Persist this completed trip after review passes."""
    prefs = state.get("trip_preferences", {})
    user_id = state.get("user_profile", {}).get("email", "anonymous")
    trip_data = {
        "destination": prefs.get("destination", ""),
        "trip_preferences": prefs,
        "itinerary": state.get("itinerary", {}),
        "budget_summary": state.get("budget_summary", {}),
    }
    _store.add_trip(user_id, trip_data)

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("memory_update_agent")

    return {
        **state,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
