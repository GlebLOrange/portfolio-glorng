"""Weather lookup powered by Open-Meteo (geocoding + forecast) with Redis caching."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.cache_json import safe_cache_json_loads
from app.core.exceptions import ApiError, NotFoundError, ValidationError
from app.core.logging import logger
from app.core.redis import cache_get, cache_set
from app.core.redis_keys import TIMEZONE_PREFIX, WEATHER_PREFIX
from app.services.world_time import WorldTimePayload, WorldTimeService

OPEN_METEO_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_CACHE_TTL = 600
GEOCODE_CACHE_TTL = 86_400
_MAX_CITY_LEN = 64
_CITY_PATTERN = re.compile(r"^[a-zA-Z\s\-'.]+$")
_COORD_PATTERN = re.compile(r"^-?\d{1,3}(\.\d+)?,-?\d{1,3}(\.\d+)?$")

_WMO_DESCRIPTIONS: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


@dataclass(frozen=True)
class ResolvedLocation:
    latitude: float
    longitude: float
    name: str
    country: str


def is_valid_location(location: str) -> bool:
    """Return True when location is a valid city name or lat,lon pair."""
    trimmed = location.strip()
    if not trimmed or len(trimmed) > _MAX_CITY_LEN:
        return False
    if _COORD_PATTERN.match(trimmed):
        lat_s, lon_s = trimmed.split(",", 1)
        try:
            lat, lon = float(lat_s), float(lon_s)
        except ValueError:
            return False
        return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0
    return bool(_CITY_PATTERN.match(trimmed))


def normalize_location(location: str) -> str:
    """Normalize location for Redis cache keys.

    Coordinate pairs are rounded to 2 decimal places to bound Redis key cardinality.
    """
    trimmed = location.strip()
    if _COORD_PATTERN.match(trimmed):
        lat_s, lon_s = trimmed.split(",", 1)
        return f"{float(lat_s):.2f},{float(lon_s):.2f}"
    return trimmed.lower()


def wmo_weather_description(code: int | None) -> str:
    """Map an Open-Meteo WMO weather code to a concise human-readable description."""
    if code is None:
        return "Unknown"
    return _WMO_DESCRIPTIONS.get(code, "Unknown")


def _format_utc_offset(hours: float) -> str:
    if hours >= 0:
        return f"+{hours:.1f}"
    return f"{hours:.1f}"


def _parse_utc_offset_hours(value: str) -> float | None:
    if ":" in value:
        sign = 1
        cleaned = value
        if cleaned.startswith("-"):
            sign = -1
            cleaned = cleaned[1:]
        elif cleaned.startswith("+"):
            cleaned = cleaned[1:]
        parts = cleaned.split(":", 1)
        try:
            hours = int(parts[0])
            minutes = int(parts[1]) if len(parts) > 1 else 0
            return sign * (hours + minutes / 60)
        except ValueError:
            return None
    try:
        return float(value)
    except ValueError:
        return None


def _world_time_zone_entry(payload: WorldTimePayload) -> dict[str, Any]:
    offset_hours = _parse_utc_offset_hours(payload.utc_offset)
    utc_offset = (
        _format_utc_offset(offset_hours)
        if offset_hours is not None
        else payload.utc_offset
    )
    return {
        "utcOffset": utc_offset,
        "timezone": payload.timezone,
        "datetime": payload.datetime,
        "utc_datetime": payload.utc_datetime,
        "unixtime": payload.unixtime,
        "dst": payload.dst,
        "abbreviation": payload.abbreviation,
    }


def _format_rounded_metric(value: object) -> str:
    if isinstance(value, int | float) and not isinstance(value, bool):
        rounded = round(float(value))
        return "0" if rounded == 0 else str(rounded)
    return ""


async def _resolve_location(
    client: httpx.AsyncClient,
    location: str,
) -> ResolvedLocation:
    trimmed = location.strip()
    if _COORD_PATTERN.match(trimmed):
        lat_s, lon_s = trimmed.split(",", 1)
        lat = float(lat_s)
        lon = float(lon_s)
        return ResolvedLocation(
            latitude=lat,
            longitude=lon,
            name=f"{lat:.2f}, {lon:.2f}",
            country="",
        )

    normalized = normalize_location(trimmed)
    geo_key = f"{TIMEZONE_PREFIX}geo:{normalized}"
    cached = await cache_get(geo_key)
    if cached is not None:
        raw = safe_cache_json_loads(cached)
        if (
            isinstance(raw, dict)
            and isinstance(raw.get("latitude"), int | float)
            and isinstance(raw.get("longitude"), int | float)
            and isinstance(raw.get("name"), str)
        ):
            return ResolvedLocation(
                latitude=float(raw["latitude"]),
                longitude=float(raw["longitude"]),
                name=raw["name"],
                country=str(raw.get("country") or ""),
            )

    try:
        resp = await client.get(
            OPEN_METEO_GEOCODING_URL,
            params={"name": trimmed, "count": 1, "language": "en", "format": "json"},
            timeout=6,
        )
    except httpx.TimeoutException:
        logger.warning("Geocoding API timeout", context={"location": normalized})
        raise ApiError(504, f"Location lookup timed out for '{trimmed}'") from None
    except httpx.HTTPError as exc:
        logger.error("Geocoding API error", error=exc, context={"location": normalized})
        raise ApiError(502, f"Location lookup unreachable for '{trimmed}'") from None

    if resp.status_code != 200:
        raise ApiError(
            502,
            f"Location lookup returned {resp.status_code} for '{trimmed}'",
        )

    payload = resp.json()
    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list) or not results:
        raise NotFoundError(f"Location '{trimmed}' not found")

    first = results[0]
    try:
        lat = float(first["latitude"])
        lon = float(first["longitude"])
    except KeyError, TypeError, ValueError:
        raise ApiError(502, f"Invalid location data for '{trimmed}'") from None

    resolved = ResolvedLocation(
        latitude=lat,
        longitude=lon,
        name=str(first.get("name") or trimmed),
        country=str(first.get("country") or ""),
    )
    await cache_set(
        geo_key,
        json.dumps(
            {
                "latitude": resolved.latitude,
                "longitude": resolved.longitude,
                "name": resolved.name,
                "country": resolved.country,
            }
        ),
        ttl=GEOCODE_CACHE_TTL,
    )
    return resolved


async def _build_time_zone_block(forecast: dict[str, Any]) -> list[dict[str, Any]]:
    iana = forecast.get("timezone")
    if isinstance(iana, str) and "/" in iana:
        world_time = await WorldTimeService().fetch_timezone_time(iana)
        if world_time is not None:
            return [_world_time_zone_entry(world_time)]

    offset_seconds = forecast.get("utc_offset_seconds")
    if isinstance(offset_seconds, int | float) and not isinstance(offset_seconds, bool):
        return [{"utcOffset": _format_utc_offset(float(offset_seconds) / 3600)}]

    return []


def _normalize_forecast_payload(
    resolved: ResolvedLocation,
    forecast: dict[str, Any],
    time_zone: list[dict[str, Any]],
) -> dict[str, Any]:
    current = forecast.get("current")
    if not isinstance(current, dict):
        raise ApiError(
            502, f"Weather API returned incomplete data for '{resolved.name}'"
        )

    raw_code = current.get("weather_code")
    wmo_code = (
        int(raw_code)
        if isinstance(raw_code, int | float) and not isinstance(raw_code, bool)
        else None
    )
    description = wmo_weather_description(wmo_code)

    condition: dict[str, Any] = {
        "temp_C": _format_rounded_metric(current.get("temperature_2m")),
        "FeelsLikeC": _format_rounded_metric(current.get("apparent_temperature")),
        "humidity": _format_rounded_metric(current.get("relative_humidity_2m")),
        "windspeedKmph": _format_rounded_metric(current.get("wind_speed_10m")),
        "weatherDesc": [{"value": description}],
    }
    if wmo_code is not None:
        condition["weatherCode"] = str(wmo_code)
    obs_time = current.get("time")
    if isinstance(obs_time, str) and obs_time:
        condition["localObsDateTime"] = obs_time

    area: dict[str, Any] = {
        "areaName": [{"value": resolved.name}],
        "country": [{"value": resolved.country}] if resolved.country else [],
        "latitude": f"{resolved.latitude:.4f}",
        "longitude": f"{resolved.longitude:.4f}",
    }

    return {
        "current_condition": [condition],
        "nearest_area": [area],
        "time_zone": time_zone,
    }


class WeatherService:
    async def get_weather(self, location: str) -> dict[str, Any]:
        trimmed = location.strip()
        if not is_valid_location(trimmed):
            raise ValidationError("Location contains invalid characters")

        normalized = normalize_location(trimmed)
        cache_key = f"{WEATHER_PREFIX}{normalized}"
        cached = await cache_get(cache_key)
        if cached:
            logger.debug("Weather cache hit", context={"location": normalized})
            data = safe_cache_json_loads(cached)
            if isinstance(data, dict) and data.get("current_condition"):
                return data

        async with httpx.AsyncClient() as client:
            resolved = await _resolve_location(client, trimmed)
            try:
                resp = await client.get(
                    OPEN_METEO_FORECAST_URL,
                    params={
                        "latitude": resolved.latitude,
                        "longitude": resolved.longitude,
                        "current": (
                            "temperature_2m,apparent_temperature,"
                            "relative_humidity_2m,weather_code,wind_speed_10m"
                        ),
                        "timezone": "auto",
                    },
                    timeout=8,
                )
            except httpx.TimeoutException:
                logger.warning("Weather API timeout", context={"location": normalized})
                raise ApiError(504, f"Weather API timed out for '{trimmed}'") from None
            except httpx.HTTPError as exc:
                logger.error(
                    "Weather API error",
                    error=exc,
                    context={"location": normalized},
                )
                raise ApiError(
                    502, f"Weather API unreachable for '{trimmed}'"
                ) from None

        if resp.status_code != 200:
            raise ApiError(
                502,
                f"Weather API returned {resp.status_code} for '{trimmed}'",
            )

        forecast = resp.json()
        if not isinstance(forecast, dict):
            raise ApiError(502, f"Weather API returned invalid data for '{trimmed}'")

        time_zone = await _build_time_zone_block(forecast)
        data = _normalize_forecast_payload(resolved, forecast, time_zone)
        await cache_set(cache_key, json.dumps(data), ttl=WEATHER_CACHE_TTL)
        logger.info("Weather fetched via Open-Meteo", context={"location": normalized})
        return data
