import requests
from langchain_core.tools import tool
from config.settings import BOOKING_API_KEY


@tool
def search_hotels(city: str, checkin: str, checkout: str, guests: int = 2, preference: str = "mid-range") -> dict:
    """Search for hotels in a city within a date range."""
    # Real Booking.com integration requires RapidAPI subscription; use mock by default
    if BOOKING_API_KEY:
        return _booking_search(city, checkin, checkout, guests, preference)
    return _mock_hotels(city, checkin, checkout, guests, preference)


def _booking_search(city, checkin, checkout, guests, preference):
    headers = {
        "X-RapidAPI-Key": BOOKING_API_KEY,
        "X-RapidAPI-Host": "booking-com.p.rapidapi.com",
    }
    try:
        loc_resp = requests.get(
            "https://booking-com.p.rapidapi.com/v1/hotels/locations",
            headers=headers,
            params={"name": city, "locale": "en-gb"},
            timeout=10,
        )
        locations = loc_resp.json()
        if not locations:
            return _mock_hotels(city, checkin, checkout, guests, preference)

        dest_id = locations[0]["dest_id"]
        hotel_resp = requests.get(
            "https://booking-com.p.rapidapi.com/v1/hotels/search",
            headers=headers,
            params={
                "dest_id": dest_id,
                "checkin_date": checkin,
                "checkout_date": checkout,
                "adults_number": guests,
                "room_number": 1,
                "locale": "en-gb",
                "currency": "INR",
                "order_by": "price",
                "filter_by_currency": "INR",
                "units": "metric",
            },
            timeout=15,
        )
        data = hotel_resp.json()
        hotels = []
        for h in data.get("result", [])[:6]:
            hotels.append(
                {
                    "name": h.get("hotel_name", "Unknown"),
                    "stars": h.get("class", 3),
                    "price_per_night": h.get("min_total_price", 3000),
                    "rating": h.get("review_score", 7.5),
                    "location": h.get("address", city),
                    "amenities": ["WiFi", "AC"],
                }
            )
        return {"city": city, "hotels": hotels, "source": "Booking.com"}
    except Exception as e:
        return {"error": str(e), **_mock_hotels(city, checkin, checkout, guests, preference)}


def _mock_hotels(city, checkin, checkout, guests, preference):
    tier_map = {
        "budget": [
            {"name": f"GoStays {city}", "stars": 2, "price_per_night": 1200, "rating": 7.2, "location": f"City Centre, {city}", "amenities": ["WiFi", "Parking"]},
            {"name": f"OYO Rooms {city}", "stars": 2, "price_per_night": 900, "rating": 6.8, "location": f"Near Bus Stand, {city}", "amenities": ["WiFi"]},
        ],
        "mid-range": [
            {"name": f"Treebo Trend {city}", "stars": 3, "price_per_night": 2500, "rating": 8.0, "location": f"Beach Road, {city}", "amenities": ["WiFi", "Pool", "Breakfast"]},
            {"name": f"Lemon Tree {city}", "stars": 3, "price_per_night": 3200, "rating": 8.3, "location": f"Market Area, {city}", "amenities": ["WiFi", "Gym", "Restaurant"]},
        ],
        "luxury": [
            {"name": f"Taj Exotica {city}", "stars": 5, "price_per_night": 12000, "rating": 9.2, "location": f"Premium Zone, {city}", "amenities": ["Pool", "Spa", "Fine Dining", "Concierge"]},
            {"name": f"Marriott {city}", "stars": 5, "price_per_night": 9500, "rating": 9.0, "location": f"Business District, {city}", "amenities": ["Pool", "Gym", "Multiple Restaurants"]},
        ],
    }
    key = "luxury" if "luxury" in preference.lower() else ("budget" if "budget" in preference.lower() else "mid-range")
    return {"city": city, "hotels": tier_map[key], "source": "mock"}
