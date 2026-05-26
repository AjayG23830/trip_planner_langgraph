from .weather_tool import get_weather_forecast
from .flight_tool import search_flights
from .hotel_tool import search_hotels
from .places_tool import get_tourist_attractions
from .calculator_tool import calculate_trip_budget, check_budget_feasibility

ALL_TOOLS = [
    get_weather_forecast,
    search_flights,
    search_hotels,
    get_tourist_attractions,
    calculate_trip_budget,
    check_budget_feasibility,
]
