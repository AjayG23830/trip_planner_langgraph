import requests
from langchain_core.tools import tool
from config.settings import AMADEUS_CLIENT_ID, AMADEUS_CLIENT_SECRET


def _get_amadeus_token() -> str | None:
    if not (AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET):
        return None
    try:
        resp = requests.post(
            "https://test.api.amadeus.com/v1/security/oauth2/token",
            data={
                "grant_type": "client_credentials",
                "client_id": AMADEUS_CLIENT_ID,
                "client_secret": AMADEUS_CLIENT_SECRET,
            },
            timeout=10,
        )
        return resp.json().get("access_token")
    except Exception:
        return None


@tool
def search_flights(origin: str, destination: str, date: str, adults: int = 1) -> dict:
    """Search for available flights between two cities on a given date."""
    token = _get_amadeus_token()
    if not token:
        return _mock_flights(origin, destination, date, adults)

    try:
        resp = requests.get(
            "https://test.api.amadeus.com/v2/shopping/flight-offers",
            headers={"Authorization": f"Bearer {token}"},
            params={
                "originLocationCode": origin[:3].upper(),
                "destinationLocationCode": destination[:3].upper(),
                "departureDate": date,
                "adults": adults,
                "max": 5,
                "currencyCode": "INR",
            },
            timeout=15,
        )
        data = resp.json()
        offers = []
        for offer in data.get("data", [])[:5]:
            seg = offer["itineraries"][0]["segments"][0]
            offers.append(
                {
                    "airline": seg.get("carrierCode", "XX"),
                    "flight_no": seg.get("number", "000"),
                    "departure": seg["departure"]["at"],
                    "arrival": seg["arrival"]["at"],
                    "duration": offer["itineraries"][0]["duration"],
                    "price_inr": float(offer["price"]["grandTotal"]),
                    "seats_available": offer.get("numberOfBookableSeats", "N/A"),
                }
            )
        return {"origin": origin, "destination": destination, "date": date, "flights": offers, "source": "Amadeus"}
    except Exception as e:
        return {"error": str(e), **_mock_flights(origin, destination, date, adults)}


def _mock_flights(origin: str, destination: str, date: str, adults: int) -> dict:
    flights = [
        {
            "airline": "IndiGo",
            "flight_no": "6E-234",
            "departure": f"{date}T06:00:00",
            "arrival": f"{date}T07:30:00",
            "duration": "1h 30m",
            "price_inr": 4500 * adults,
            "seats_available": 12,
        },
        {
            "airline": "Air India",
            "flight_no": "AI-779",
            "departure": f"{date}T09:30:00",
            "arrival": f"{date}T11:10:00",
            "duration": "1h 40m",
            "price_inr": 5800 * adults,
            "seats_available": 8,
        },
        {
            "airline": "SpiceJet",
            "flight_no": "SG-112",
            "departure": f"{date}T14:00:00",
            "arrival": f"{date}T15:30:00",
            "duration": "1h 30m",
            "price_inr": 3900 * adults,
            "seats_available": 20,
        },
    ]
    return {"origin": origin, "destination": destination, "date": date, "flights": flights, "source": "mock"}
