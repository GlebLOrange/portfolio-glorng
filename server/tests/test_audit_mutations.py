"""Audit events emitted by URL mutations."""

import pytest
from httpx import AsyncClient

from app.db.registry import DatabaseRegistry


async def _audit_action(registry: DatabaseRegistry, action: str) -> dict | None:
    return await registry.mongo_db.audit_events.find_one({"action": action})


@pytest.mark.asyncio
async def test_url_create_emits_audit(
    auth_client: AsyncClient,
    registry: DatabaseRegistry,
) -> None:
    resp = await auth_client.post(
        "/api/tools/url-shortener",
        json={"original_url": "https://audit-example.com", "title": "Audit"},
    )
    assert resp.status_code == 201
    url_id = resp.json()["id"]

    row = await _audit_action(registry, "url.created")
    assert row is not None
    assert row["resource_type"] == "url"
    assert row["resource_id"] == url_id


@pytest.mark.asyncio
async def test_url_delete_emits_audit(
    auth_client: AsyncClient,
    registry: DatabaseRegistry,
) -> None:
    create = await auth_client.post(
        "/api/tools/url-shortener",
        json={"original_url": "https://audit-delete.com"},
    )
    url_id = create.json()["id"]

    resp = await auth_client.delete(f"/api/tools/url-shortener/{url_id}")
    assert resp.status_code == 204

    row = await _audit_action(registry, "url.deleted")
    assert row is not None
    assert row["resource_id"] == url_id
