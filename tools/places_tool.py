import requests
from langchain_core.tools import tool
from config.settings import GOOGLE_PLACES_API_KEY


@tool
def get_tourist_attractions(city: str, interests: list[str] | None = None) -> dict:
    """Fetch tourist attractions and points of interest for a city."""
    if GOOGLE_PLACES_API_KEY:
        return _google_places_search(city, interests or [])
    return _mock_places(city, interests or [])


def _google_places_search(city: str, interests: list) -> dict:
    query = f"tourist attractions in {city}"
    if interests:
        query = f"{' '.join(interests[:3])} in {city}"
    try:
        resp = requests.get(
            "https://maps.googleapis.com/maps/api/place/textsearch/json",
            params={"query": query, "key": GOOGLE_PLACES_API_KEY, "type": "tourist_attraction"},
            timeout=10,
        )
        data = resp.json()
        places = []
        for p in data.get("results", [])[:8]:
            places.append(
                {
                    "name": p["name"],
                    "rating": p.get("rating", 0),
                    "address": p.get("formatted_address", ""),
                    "category": p.get("types", ["attraction"])[0],
                    "open_now": p.get("opening_hours", {}).get("open_now", True),
                }
            )
        return {"city": city, "attractions": places, "source": "Google Places"}
    except Exception as e:
        return {"error": str(e), **_mock_places(city, interests)}


def _mock_places(city: str, interests: list) -> dict:
    goa_places = [
        {"name": "Baga Beach", "rating": 4.4, "category": "beach", "entry_fee": 0, "timings": "24 hrs", "best_time": "evening"},
        {"name": "Calangute Beach", "rating": 4.3, "category": "beach", "entry_fee": 0, "timings": "24 hrs", "best_time": "morning"},
        {"name": "Fort Aguada", "rating": 4.5, "category": "heritage", "entry_fee": 30, "timings": "9AM-6PM", "best_time": "morning"},
        {"name": "Dudhsagar Falls", "rating": 4.6, "category": "nature", "entry_fee": 400, "timings": "8AM-5PM", "best_time": "morning"},
        {"name": "Basilica of Bom Jesus", "rating": 4.6, "category": "religious", "entry_fee": 0, "timings": "9AM-6:30PM", "best_time": "morning"},
        {"name": "Anjuna Flea Market", "rating": 4.2, "category": "shopping", "entry_fee": 0, "timings": "8AM-6PM", "best_time": "morning"},
        {"name": "Club Cubana", "rating": 4.1, "category": "nightlife", "entry_fee": 1000, "timings": "9PM-4AM", "best_time": "night"},
        {"name": "Casino Royale", "rating": 4.0, "category": "entertainment", "entry_fee": 2000, "timings": "24 hrs", "best_time": "evening"},
    ]

    generic_places = [
        {"name": f"{city} Old Town", "rating": 4.3, "category": "heritage", "entry_fee": 50, "timings": "9AM-6PM", "best_time": "morning"},
        {"name": f"{city} Beach/Lake", "rating": 4.4, "category": "nature", "entry_fee": 0, "timings": "24 hrs", "best_time": "evening"},
        {"name": f"{city} Museum", "rating": 4.2, "category": "museum", "entry_fee": 100, "timings": "10AM-5PM", "best_time": "afternoon"},
        {"name": f"{city} Market", "rating": 4.1, "category": "shopping", "entry_fee": 0, "timings": "9AM-8PM", "best_time": "morning"},
        {"name": f"{city} Temple/Church", "rating": 4.5, "category": "religious", "entry_fee": 0, "timings": "6AM-8PM", "best_time": "morning"},
    ]

    places = goa_places if "goa" in city.lower() else generic_places
    restaurants = [
        {"name": f"Spice Garden {city}", "cuisine": "Indian", "avg_cost": 800, "rating": 4.3},
        {"name": f"Seahorse Restaurant {city}", "cuisine": "Seafood", "avg_cost": 1200, "rating": 4.5},
        {"name": f"The Local Bite", "cuisine": "Street Food", "avg_cost": 300, "rating": 4.2},
    ]
    return {"city": city, "attractions": places, "restaurants": restaurants, "source": "mock"}
