import requests
from langchain_core.tools import tool
from config.settings import OPENWEATHER_API_KEY


@tool
def get_weather_forecast(city: str, days: int = 7) -> dict:
    """Fetch weather forecast for a city using OpenWeatherMap API."""
    if not OPENWEATHER_API_KEY:
        return _mock_weather(city, days)

    try:
        geo_url = "http://api.openweathermap.org/geo/1.0/direct"
        geo_resp = requests.get(geo_url, params={"q": city, "limit": 1, "appid": OPENWEATHER_API_KEY}, timeout=10)
        geo_data = geo_resp.json()
        if not geo_data:
            return _mock_weather(city, days)

        lat, lon = geo_data[0]["lat"], geo_data[0]["lon"]

        forecast_url = "https://api.openweathermap.org/data/2.5/forecast"
        resp = requests.get(
            forecast_url,
            params={"lat": lat, "lon": lon, "appid": OPENWEATHER_API_KEY, "units": "metric", "cnt": days * 8},
            timeout=10,
        )
        data = resp.json()

        daily: dict = {}
        for item in data.get("list", []):
            date = item["dt_txt"].split(" ")[0]
            if date not in daily:
                daily[date] = {"temp_min": 999, "temp_max": -999, "descriptions": [], "humidity": []}
            daily[date]["temp_min"] = min(daily[date]["temp_min"], item["main"]["temp_min"])
            daily[date]["temp_max"] = max(daily[date]["temp_max"], item["main"]["temp_max"])
            daily[date]["descriptions"].append(item["weather"][0]["description"])
            daily[date]["humidity"].append(item["main"]["humidity"])

        forecast = []
        for date, d in list(daily.items())[:days]:
            forecast.append(
                {
                    "date": date,
                    "temp_min": round(d["temp_min"], 1),
                    "temp_max": round(d["temp_max"], 1),
                    "description": max(set(d["descriptions"]), key=d["descriptions"].count),
                    "humidity": round(sum(d["humidity"]) / len(d["humidity"]), 1),
                }
            )

        return {"city": city, "forecast": forecast, "source": "OpenWeatherMap"}

    except Exception as e:
        return {"error": str(e), **_mock_weather(city, days)}


def _mock_weather(city: str, days: int) -> dict:
    """Fallback mock weather data when API key is absent."""
    import datetime

    today = datetime.date.today()
    forecast = []
    for i in range(days):
        d = today + datetime.timedelta(days=i)
        forecast.append(
            {
                "date": str(d),
                "temp_min": 26,
                "temp_max": 33,
                "description": "partly cloudy",
                "humidity": 78,
            }
        )
    return {"city": city, "forecast": forecast, "source": "mock"}
