"""Fetch and interpret weather data for the destination."""
import json
from langchain_core.messages import SystemMessage, HumanMessage
from tools.weather_tool import get_weather_forecast
from state.trip_state import TripPlannerState
from agents.base_agent import get_llm

SYSTEM_PROMPT = """You are the Weather Agent. Analyze the weather forecast data for the trip and return a JSON with:
- forecast: list of daily forecasts
- alerts: list of weather warnings (e.g., heavy rain, extreme heat)
- best_time_to_visit: recommendation string
- packing_suggestions: list of packing tips based on weather

Return ONLY valid JSON.
"""


def weather_node(state: TripPlannerState) -> TripPlannerState:
    prefs = state.get("trip_preferences", {})
    destination = prefs.get("destination", "Goa")
    days = prefs.get("duration_days", 5)

    raw_weather = get_weather_forecast.invoke({"city": destination, "days": days})

    llm = get_llm()
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Trip to {destination} for {days} days.\nWeather data: {json.dumps(raw_weather)}"),
    ])

    raw = response.content.strip()
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        weather_data = json.loads(raw)
    except json.JSONDecodeError:
        weather_data = {
            "forecast": raw_weather.get("forecast", []),
            "alerts": [],
            "best_time_to_visit": "Morning hours are best",
            "packing_suggestions": ["Light cotton clothes", "Sunscreen", "Rain jacket"],
        }

    decision = state.get("orchestrator_decision", {})
    completed = list(decision.get("completed_agents", []))
    completed.append("weather_agent")

    return {
        **state,
        "weather_data": weather_data,
        "orchestrator_decision": {**decision, "completed_agents": completed},
    }
