"""Fetch weather data from wttr.in (no API key required)."""

from __future__ import annotations

import logging

import aiohttp

from dataflow.pipeline.base import DataSource

logger = logging.getLogger(__name__)


class WeatherSource(DataSource):
    """Fetches current weather and forecast from wttr.in."""

    def __init__(self, city: str = "New York") -> None:
        self.city = city

    @property
    def name(self) -> str:
        return "weather"

    async def fetch(self, session: aiohttp.ClientSession) -> list[dict]:
        url = f"https://wttr.in/{self.city}?format=j1"
        try:
            async with session.get(url) as resp:
                if resp.status != 200:
                    logger.warning("wttr.in returned %d", resp.status)
                    return []
                data = await resp.json(content_type=None)
                return [data]
        except (aiohttp.ClientError, ValueError) as e:
            logger.error("Failed to fetch weather: %s", e)
            return []

    def transform(self, raw: list[dict]) -> list[dict]:
        """Extract key weather metrics into a flat structure."""
        if not raw:
            return []

        data = raw[0]
        current = data.get("current_condition", [{}])[0]

        result = {
            "city": self.city,
            "temp_c": current.get("temp_C", ""),
            "temp_f": current.get("temp_F", ""),
            "feels_like_c": current.get("FeelsLikeC", ""),
            "humidity": current.get("humidity", ""),
            "description": current.get("weatherDesc", [{}])[0].get("value", ""),
            "wind_speed_kmh": current.get("windspeedKmph", ""),
            "wind_dir": current.get("winddir16Point", ""),
            "visibility_km": current.get("visibility", ""),
            "uv_index": current.get("uvIndex", ""),
            "_source": self.name,
        }

        # Add 3-day forecast summary
        forecast_days = []
        for day in data.get("weather", [])[:3]:
            forecast_days.append({
                "date": day.get("date", ""),
                "max_c": day.get("maxtempC", ""),
                "min_c": day.get("mintempC", ""),
                "avg_temp_c": day.get("avgtempC", ""),
                "description": day.get("hourly", [{}])[4].get(
                    "weatherDesc", [{}]
                )[0].get("value", "") if len(day.get("hourly", [])) > 4 else "",
            })

        result["forecast"] = forecast_days
        return [result]
