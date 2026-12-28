"""The three real CrewAI tools used by TravelMate AI."""
from __future__ import annotations

import json
import re
import requests
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
from tavily import TavilyClient

from config import TAVILY_API_KEY


WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog", 51: "Light drizzle",
    53: "Moderate drizzle", 55: "Dense drizzle", 56: "Freezing drizzle",
    57: "Dense freezing drizzle", 61: "Slight rain", 63: "Moderate rain",
    65: "Heavy rain", 66: "Freezing rain", 67: "Heavy freezing rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    77: "Snow grains", 80: "Rain showers", 81: "Moderate rain showers",
    82: "Violent rain showers", 85: "Snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail",
    99: "Thunderstorm with heavy hail",
}


# TOOL 1: Tavily destination search
class DestinationSearchInput(BaseModel):
    query: str = Field(..., description="Travel research query, including destination.")


class DestinationSearchTool(BaseTool):
    name: str = "Destination Search Tool"
    description: str = (
        "Search the live web for real attractions, historic places, restaurants, "
        "hotels and stay areas, activities, travel tips, and source URLs."
    )
    args_schema: type[BaseModel] = DestinationSearchInput

    def _run(self, query: str) -> str:
        if not TAVILY_API_KEY:
            return json.dumps({"error": "TAVILY_API_KEY is not configured."})
        try:
            client = TavilyClient(api_key=TAVILY_API_KEY)
            result = client.search(
                query=f"Travel guide: {query}",
                search_depth="basic",
                topic="general",
                max_results=6,
                include_answer=True,
            )
            return json.dumps({
                "query": query,
                "answer": result.get("answer", ""),
                "sources": [
                    {
                        "title": item.get("title", ""),
                        "url": item.get("url", ""),
                        "content": item.get("content", ""),
                    }
                    for item in result.get("results", [])
                ],
            }, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"error": f"Destination search failed: {exc}"})


# TOOL 2: Open-Meteo weather checker
class WeatherInput(BaseModel):
    destination: str = Field(..., description="City or destination name.")
    forecast_days: int = Field(default=5, ge=1, le=7)


class WeatherCheckerTool(BaseTool):
    name: str = "Weather Checker Tool"
    description: str = (
        "Get real current weather and daily forecast from Open-Meteo for a "
        "destination. Returns temperature, conditions, rain chance, and travel advice."
    )
    args_schema: type[BaseModel] = WeatherInput

    def _run(self, destination: str, forecast_days: int = 5) -> str:
        try:
            geo = requests.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": destination, "count": 1, "language": "en", "format": "json"},
                timeout=15,
            )
            geo.raise_for_status()
            places = geo.json().get("results", [])
            if not places:
                return json.dumps({"error": f"Location not found: {destination}"})
            place = places[0]

            response = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": place["latitude"],
                    "longitude": place["longitude"],
                    "current": (
                        "temperature_2m,relative_humidity_2m,apparent_temperature,"
                        "precipitation,rain,weather_code,wind_speed_10m"
                    ),
                    "daily": (
                        "weather_code,temperature_2m_max,temperature_2m_min,"
                        "precipitation_probability_max,precipitation_sum"
                    ),
                    "forecast_days": max(1, min(int(forecast_days), 7)),
                    "timezone": "auto",
                },
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
            current = data.get("current", {})
            daily = data.get("daily", {})
            forecast = []
            for index, day in enumerate(daily.get("time", [])):
                code = daily["weather_code"][index]
                forecast.append({
                    "date": day,
                    "condition": WEATHER_CODES.get(code, "Unknown"),
                    "high_c": daily["temperature_2m_max"][index],
                    "low_c": daily["temperature_2m_min"][index],
                    "rain_probability_percent": daily["precipitation_probability_max"][index],
                    "precipitation_mm": daily["precipitation_sum"][index],
                })
            rain_chance = max(
                [item.get("rain_probability_percent") or 0 for item in forecast],
                default=0,
            )
            advice = (
                "Carry rain protection and keep outdoor activities flexible."
                if rain_chance >= 60
                else "Check the daily forecast before departure and plan outdoor activities accordingly."
            )
            return json.dumps({
                "location": ", ".join(filter(None, [
                    place.get("name"), place.get("admin1"), place.get("country")
                ])),
                "current": {
                    "temperature_c": current.get("temperature_2m"),
                    "feels_like_c": current.get("apparent_temperature"),
                    "condition": WEATHER_CODES.get(current.get("weather_code"), "Unknown"),
                    "humidity_percent": current.get("relative_humidity_2m"),
                    "precipitation_mm": current.get("precipitation"),
                    "wind_speed_kmh": current.get("wind_speed_10m"),
                },
                "forecast": forecast,
                "travel_advice": advice,
                "source": "Open-Meteo",
            }, ensure_ascii=False)
        except requests.RequestException as exc:
            return json.dumps({"error": f"Weather request failed: {exc}"})
        except Exception as exc:
            return json.dumps({"error": f"Weather lookup failed: {exc}"})


# TOOL 3: Python itinerary generator
class ItineraryInput(BaseModel):
    destination: str = Field(..., description="Trip destination.")
    days: int = Field(..., ge=1, le=14)
    interests: str = Field(default="popular attractions and local culture")
    budget: str = Field(default="moderate")
    available_attractions: str = Field(default="")
    weather_information: str = Field(default="")
    existing_plan: str = Field(default="")
    change_request: str = Field(default="")


class ItineraryGeneratorTool(BaseTool):
    name: str = "Itinerary Generator Tool"
    description: str = (
        "Generate or modify a structured day-wise itinerary using destination, "
        "trip duration, interests, budget, available attractions, and weather."
    )
    args_schema: type[BaseModel] = ItineraryInput

    def _run(
        self,
        destination: str,
        days: int,
        interests: str = "popular attractions and local culture",
        budget: str = "moderate",
        available_attractions: str = "",
        weather_information: str = "",
        existing_plan: str = "",
        change_request: str = "",
    ) -> str:
        days = max(1, min(int(days), 14))
        attractions = [line.strip(" •-\t") for line in available_attractions.splitlines() if line.strip()]
        budget_guidance = {
            "budget": "Prefer free or low-cost attractions, public transport, and affordable food.",
            "moderate": "Balance paid highlights with free sights and reasonably priced food.",
            "luxury": "Consider premium experiences, comfortable transfers, and higher-end dining.",
        }.get(budget.lower(), "Balance cost and comfort.")

        itinerary = []
        for day in range(1, days + 1):
            morning = "Explore a major attraction or landmark; start early where practical."
            afternoon = "Visit a nearby museum, market, viewpoint, or neighborhood and take a lunch break."
            evening = "Enjoy local food and a relaxed evening activity."
            if day == 1:
                morning = "Arrive, check in, and explore an attraction close to your accommodation."
            if day == days:
                evening = "Keep the evening flexible for a final nearby experience or departure preparation."
            if attractions:
                morning = f"Consider researched attraction: {attractions[(day - 1) % len(attractions)]}"
            itinerary.append({
                "day": day,
                "morning": morning,
                "afternoon": afternoon,
                "evening": evening,
            })

        return json.dumps({
            "destination": destination,
            "duration_days": days,
            "interests": interests,
            "budget": budget,
            "budget_guidance": budget_guidance,
            "weather_information": weather_information[:2000],
            "existing_plan": existing_plan[:2500],
            "requested_change": change_request,
            "itinerary": itinerary,
            "note": "Confirm opening hours, tickets, travel times, and local conditions before departure.",
        }, ensure_ascii=False)


def get_travel_tools():
    """Return exactly the three tools assigned to TravelPlannerAgent."""
    return [
        DestinationSearchTool(),
        WeatherCheckerTool(),
        ItineraryGeneratorTool(),
    ]


def find_destination_coordinates(destination: str):
    """Resolve a destination center for the optional Folium map."""
    try:
        response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": destination, "count": 1, "language": "en", "format": "json"},
            timeout=12,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
        if not results:
            return None
        place = results[0]
        label = ", ".join(filter(None, [
            place.get("name"), place.get("admin1"), place.get("country")
        ]))
        return float(place["latitude"]), float(place["longitude"]), label
    except Exception:
        return None
