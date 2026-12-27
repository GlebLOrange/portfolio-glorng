from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from httpx import AsyncClient

from app.core.security import create_access_token
from app.db.registry import DatabaseRegistry
from app.services.weather import OPEN_METEO_FORECAST_URL, OPEN_METEO_GEOCODING_URL
from tests.factories import create_user

GEOCODE_LONDON = {
    "results": [
        {
            "name": "London",
            "country": "United Kingdom",
            "latitude": 51.5085,
            "longitude": -0.1257,
        }
    ]
}

FORECAST_LONDON = {
    "latitude": 51.5085,
    "longitude": -0.1257,
    "timezone": "Europe/London",
    "timezone_abbreviation": "BST",
    "utc_offset_seconds": 3600,
    "current": {
        "time": "2026-06-06T13:00",
        "temperature_2m": 20.4,
        "apparent_temperature": 19.1,
        "relative_humidity_2m": 50,
        "weather_code": 2,
        "wind_speed_10m": 10.2,
    },
}


def _mock_open_meteo_client(
    *,
    geocode_payload: dict[str, Any] | None = None,
    forecast_payload: dict[str, Any] | None = None,
    geocode_status: int = 200,
    forecast_status: int = 200,
) -> MagicMock:
    geo_body = GEOCODE_LONDON if geocode_payload is None else geocode_payload
    fc_body = FORECAST_LONDON if forecast_payload is None else forecast_payload

    async def _fake_get(url: str, **_kwargs: Any) -> MagicMock:
        resp = MagicMock()
        if url == OPEN_METEO_GEOCODING_URL:
            resp.status_code = geocode_status
            resp.json.return_value = geo_body
        elif url == OPEN_METEO_FORECAST_URL:
            resp.status_code = forecast_status
            resp.json.return_value = fc_body
        else:
            raise AssertionError(f"Unexpected upstream URL: {url}")
        return resp

    mock_client = MagicMock()
    mock_client.get = AsyncMock(side_effect=_fake_get)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)
    return mock_client


@pytest.mark.asyncio
async def test_weather_lookup_invalid_city(client: AsyncClient) -> None:
    resp = await client.get("/api/weather/lookup/Paris123")
    assert resp.status_code == 422
    assert "invalid" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_weather_lookup_public_open_meteo(client: AsyncClient) -> None:
    mock_client = _mock_open_meteo_client()
    with patch(
        "app.services.weather.httpx.AsyncClient",
        return_value=mock_client,
    ):
        resp = await client.get("/api/weather/lookup/London")

    assert resp.status_code == 200
    body = resp.json()
    cond = body["current_condition"][0]
    assert cond["temp_C"] == "20"
    assert cond["FeelsLikeC"] == "19"
    assert cond["humidity"] == "50"
    assert cond["windspeedKmph"] == "10"
    assert cond["weatherCode"] == "2"
    assert cond["weatherDesc"] == [{"value": "Partly cloudy"}]
    assert body["nearest_area"][0]["areaName"] == [{"value": "London"}]
    assert body["nearest_area"][0]["country"] == [{"value": "United Kingdom"}]
    assert body["time_zone"][0]["timezone"] == "Europe/London"
    assert isinstance(body["time_zone"][0]["unixtime"], int)


@pytest.mark.asyncio
async def test_weather_lookup_unknown_city_returns_404(client: AsyncClient) -> None:
    mock_client = _mock_open_meteo_client(geocode_payload={"results": []})
    with patch(
        "app.services.weather.httpx.AsyncClient",
        return_value=mock_client,
    ):
        resp = await client.get("/api/weather/lookup/NoSuchCityXYZ")

    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_weather_lookup_coords_skips_geocoding(client: AsyncClient) -> None:
    mock_client = _mock_open_meteo_client()
    with patch(
        "app.services.weather.httpx.AsyncClient",
        return_value=mock_client,
    ):
        resp = await client.get("/api/weather/lookup/51.1000,17.0333")

    assert resp.status_code == 200
    mock_client.get.assert_awaited_once()
    call_args = mock_client.get.await_args
    assert call_args.args[0] == OPEN_METEO_FORECAST_URL
    assert call_args.kwargs["params"]["latitude"] == pytest.approx(51.1)
    assert call_args.kwargs["params"]["longitude"] == pytest.approx(17.0333)


@pytest.mark.asyncio
async def test_weather_lookup_timeout_returns_504(client: AsyncClient) -> None:
    mock_client = MagicMock()
    mock_client.get = AsyncMock(side_effect=httpx.ReadTimeout("timeout"))
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    with patch(
        "app.services.weather.httpx.AsyncClient",
        return_value=mock_client,
    ):
        resp = await client.get("/api/weather/lookup/51.10,17.03")

    assert resp.status_code == 504


@pytest.mark.asyncio
async def test_weather_locations_unauthorized(client: AsyncClient) -> None:
    resp = await client.get("/api/weather/locations")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_weather_location_mutations_unauthorized(client: AsyncClient) -> None:
    create_resp = await client.post(
        "/api/weather/locations",
        json={"query": "London"},
    )
    assert create_resp.status_code == 401

    delete_resp = await client.delete("/api/weather/locations/1")
    assert delete_resp.status_code == 401

    reorder_resp = await client.put(
        "/api/weather/locations/reorder",
        json={"ordered_ids": [1]},
    )
    assert reorder_resp.status_code == 401


@pytest.mark.asyncio
async def test_weather_config(client: AsyncClient) -> None:
    resp = await client.get("/api/weather/config")
    assert resp.status_code == 200
    data = resp.json()
    assert "label" not in data
    assert data["query"] == "Wroclaw"

    legacy_resp = await client.get("/api/time-date-weather-location/config")
    assert legacy_resp.status_code == 200
    assert legacy_resp.json() == data


@pytest.mark.asyncio
async def test_weather_location_crud(auth_client: AsyncClient) -> None:
    with patch(
        "app.services.weather.httpx.AsyncClient",
        return_value=_mock_open_meteo_client(),
    ):
        create_resp = await auth_client.post(
            "/api/weather/locations",
            json={"query": "London"},
        )
        assert create_resp.status_code == 201
        created = create_resp.json()
        assert "label" not in created
        assert created["query"] == "London"

        list_resp = await auth_client.get("/api/weather/locations")
        assert list_resp.status_code == 200
        assert len(list_resp.json()) == 1

        delete_resp = await auth_client.delete(
            f"/api/weather/locations/{created['id']}"
        )
        assert delete_resp.status_code == 204

        list_after = await auth_client.get("/api/weather/locations")
        assert list_after.json() == []


@pytest.mark.asyncio
async def test_weather_location_cannot_delete_default(auth_client: AsyncClient) -> None:
    with patch(
        "app.services.weather.httpx.AsyncClient",
        return_value=_mock_open_meteo_client(),
    ):
        create_resp = await auth_client.post(
            "/api/weather/locations",
            json={"query": "Wroclaw"},
        )
        assert create_resp.status_code == 201
        created = create_resp.json()

        delete_resp = await auth_client.delete(
            f"/api/weather/locations/{created['id']}"
        )
        assert delete_resp.status_code == 422
        assert "default" in delete_resp.json()["detail"].lower()

        list_resp = await auth_client.get("/api/weather/locations")
        assert len(list_resp.json()) == 1
        assert list_resp.json()[0]["id"] == created["id"]


@pytest.mark.asyncio
async def test_weather_location_duplicate(auth_client: AsyncClient) -> None:
    with patch(
        "app.services.weather.httpx.AsyncClient",
        return_value=_mock_open_meteo_client(),
    ):
        first = await auth_client.post(
            "/api/weather/locations",
            json={"query": "Minsk"},
        )
        assert first.status_code == 201

        second = await auth_client.post(
            "/api/weather/locations",
            json={"query": "Minsk"},
        )
        assert second.status_code == 422
        assert "already" in second.json()["detail"].lower()


@pytest.mark.asyncio
async def test_weather_location_invalid_query(auth_client: AsyncClient) -> None:
    resp = await auth_client.post(
        "/api/weather/locations",
        json={"query": "Paris123"},
    )
    assert resp.status_code == 422
    assert "invalid" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_weather_location_delete_other_user_forbidden(
    client: AsyncClient,
    registry: DatabaseRegistry,
) -> None:
    owner = await create_user(registry, email="owner@example.com", password="pass12345")
    other = await create_user(registry, email="other@example.com", password="pass12345")

    owner_token = create_access_token(str(owner.public_id))
    other_token = create_access_token(str(other.public_id))

    with patch(
        "app.services.weather.httpx.AsyncClient",
        return_value=_mock_open_meteo_client(),
    ):
        create_resp = await client.post(
            "/api/weather/locations",
            json={"query": "London"},
            headers={"Authorization": f"Bearer {owner_token}"},
        )
        assert create_resp.status_code == 201
        location_id = create_resp.json()["id"]

        delete_resp = await client.delete(
            f"/api/weather/locations/{location_id}",
            headers={"Authorization": f"Bearer {other_token}"},
        )
        assert delete_resp.status_code == 404
