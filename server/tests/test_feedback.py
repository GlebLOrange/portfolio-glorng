from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.db.registry import DatabaseRegistry
from tests.factories import create_feedback


@pytest.fixture
def mock_notify():
    with (
        patch("app.routers.feedback.notify_admin", new_callable=AsyncMock) as tg_mock,
        patch(
            "app.services.feedback.get_email_backend",
            return_value=AsyncMock(send=AsyncMock()),
        ) as backend_mock,
    ):
        tg_mock.email_backend = backend_mock.return_value
        yield tg_mock


class TestCreateFeedback:
    async def test_create_feedback(self, client: AsyncClient, mock_notify: AsyncMock):
        resp = await client.post(
            "/api/feedback",
            json={
                "email": "test@example.com",
                "theme": "Hello",
                "message": "Great site!",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == "test@example.com"
        assert data["theme"] == "Hello"
        assert data["status"] == "unread"
        mock_notify.assert_called_once()

    async def test_create_feedback_invalid_email(self, client: AsyncClient):
        resp = await client.post(
            "/api/feedback",
            json={
                "email": "not-an-email",
                "theme": "Test",
                "message": "Body",
            },
        )
        assert resp.status_code == 422

    async def test_create_feedback_empty_theme(self, client: AsyncClient):
        resp = await client.post(
            "/api/feedback",
            json={
                "email": "test@example.com",
                "theme": "",
                "message": "Body",
            },
        )
        assert resp.status_code == 422

    async def test_create_feedback_message_too_long(self, client: AsyncClient):
        resp = await client.post(
            "/api/feedback",
            json={
                "email": "test@example.com",
                "theme": "Test",
                "message": "x" * 5001,
            },
        )
        assert resp.status_code == 422

    async def test_create_feedback_sanitizes_theme_and_message(
        self, client: AsyncClient, mock_notify: AsyncMock
    ):
        resp = await client.post(
            "/api/feedback",
            json={
                "email": "test@example.com",
                "theme": "  Hello\x00 world  ",
                "message": "  Great\x00 site!  ",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["theme"] == "Hello world"
        assert data["message"] == "Great site!"
        mock_notify.assert_called_once()

    async def test_create_feedback_with_author_and_rating_notifies_email_and_telegram(
        self, client: AsyncClient, mock_notify: AsyncMock
    ):
        resp = await client.post(
            "/api/feedback",
            json={
                "author_name": "Elena K.",
                "email": "elena@example.com",
                "theme": "Portfolio & Tools",
                "rating": 5,
                "message": "Clean layout and fast utilities.",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["author_name"] == "Elena K."
        assert data["rating"] == 5
        assert data["is_public"] is False
        mock_notify.assert_called_once()
        tg_text = mock_notify.call_args.args[0]
        assert "Elena K." in tg_text
        assert "5/5" in tg_text
        assert f"/tools/send-email?feedback_id={data['id']}" in tg_text
        assert f"/admin/feedback?focus={data['id']}" in tg_text

        email_send = mock_notify.email_backend.send
        email_send.assert_called_once()
        send_args = email_send.call_args
        assert "Portfolio & Tools" in send_args.args[1]
        assert f"/tools/send-email?feedback_id={data['id']}" in send_args.args[2]
        assert send_args.kwargs["reply_to"] == "elena@example.com"


class TestPublicReviewsAndModeration:
    async def test_public_reviews_returns_preloaded_without_emails(
        self, client: AsyncClient
    ):
        resp = await client.get("/api/feedback/public")
        assert resp.status_code == 200
        data = resp.json()
        assert data["preloaded"] is True
        assert data["total"] >= 4
        assert data["average_rating"] is not None
        for item in data["items"]:
            assert "email" not in item
            assert "status" not in item

    async def test_publish_review_surfaces_it_publicly_without_email(
        self,
        client: AsyncClient,
        auth_client: AsyncClient,
        registry: DatabaseRegistry,
    ):
        fb = await create_feedback(
            registry,
            author_name="Alex V.",
            email="private-alex@example.com",
            theme="Weather Tool",
            message="Open-Meteo lookup works great.",
            rating=5,
            is_public=False,
        )
        # Private review does not appear before moderation.
        before = await client.get("/api/feedback/public")
        assert before.json()["preloaded"] is True

        publish = await auth_client.patch(
            f"/api/feedback/{fb.id}/visibility",
            json={"is_public": True},
        )
        assert publish.status_code == 200
        assert publish.json()["is_public"] is True

        after = await client.get("/api/feedback/public")
        assert after.status_code == 200
        payload = after.json()
        assert payload["preloaded"] is False
        assert payload["total"] == 1
        assert payload["items"][0]["author_name"] == "Alex V."
        assert payload["items"][0]["rating"] == 5
        assert "email" not in payload["items"][0]

    async def test_get_feedback_by_id_requires_auth(
        self,
        client: AsyncClient,
        registry: DatabaseRegistry,
    ):
        fb = await create_feedback(
            registry,
            author_name="Dana",
            email="dana@example.com",
            theme="API Design",
            message="Crisp endpoints.",
            rating=4,
        )
        unauth = await client.get(f"/api/feedback/{fb.id}")
        assert unauth.status_code == 401

    async def test_get_feedback_by_id_returns_item_for_admin(
        self,
        auth_client: AsyncClient,
        registry: DatabaseRegistry,
    ):
        fb = await create_feedback(
            registry,
            author_name="Dana",
            email="dana@example.com",
            theme="API Design",
            message="Crisp endpoints.",
            rating=4,
        )
        authed = await auth_client.get(f"/api/feedback/{fb.id}")
        assert authed.status_code == 200
        assert authed.json()["email"] == "dana@example.com"
        assert authed.json()["author_name"] == "Dana"
        assert authed.json()["rating"] == 4


class TestListFeedback:
    async def test_list_requires_auth(self, client: AsyncClient):
        resp = await client.get("/api/feedback")
        assert resp.status_code == 401

    async def test_list_feedback(
        self, auth_client: AsyncClient, registry: DatabaseRegistry
    ):
        await create_feedback(registry, theme="First")
        await create_feedback(registry, theme="Second")
        resp = await auth_client.get("/api/feedback")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 2
        themes = {item["theme"] for item in data["items"]}
        assert themes == {"First", "Second"}

    async def test_list_empty(self, auth_client: AsyncClient):
        resp = await auth_client.get("/api/feedback")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["per_page"] == 25

    async def test_list_pagination_and_status_filter(
        self, auth_client: AsyncClient, registry: DatabaseRegistry
    ):
        await create_feedback(registry, theme="Unread", status="unread")
        await create_feedback(registry, theme="Archived", status="archived")
        resp = await auth_client.get(
            "/api/feedback",
            params={"status": "unread", "page": 1, "per_page": 1},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["theme"] == "Unread"

    async def test_list_sorts_by_created_at(
        self, auth_client: AsyncClient, registry: DatabaseRegistry
    ):
        """Default is newest created_at first; created_asc reverses."""
        # mongomock does not order tz-aware datetimes, so pass explicit naive
        # timestamps to make the sort assertion deterministic.
        first = await create_feedback(
            registry,
            theme="Older",
            created_at=datetime(2026, 1, 1),
        )
        second = await create_feedback(
            registry,
            theme="Newer",
            created_at=datetime(2026, 1, 2),
        )
        desc = await auth_client.get("/api/feedback")
        assert desc.status_code == 200
        desc_ids = [item["id"] for item in desc.json()["items"]]
        assert desc_ids.index(second.id) < desc_ids.index(first.id)

        asc = await auth_client.get(
            "/api/feedback",
            params={"sort": "created_asc"},
        )
        assert asc.status_code == 200
        asc_ids = [item["id"] for item in asc.json()["items"]]
        assert asc_ids.index(first.id) < asc_ids.index(second.id)


class TestUpdateFeedbackStatus:
    async def test_update_status_requires_auth(self, client: AsyncClient):
        resp = await client.patch("/api/feedback/1/status", json={"status": "read"})
        assert resp.status_code == 401

    async def test_mark_as_read(
        self, auth_client: AsyncClient, registry: DatabaseRegistry
    ):
        fb = await create_feedback(registry)
        resp = await auth_client.patch(
            f"/api/feedback/{fb.id}/status", json={"status": "read"}
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "read"

    async def test_mark_as_archived(
        self, auth_client: AsyncClient, registry: DatabaseRegistry
    ):
        fb = await create_feedback(registry)
        resp = await auth_client.patch(
            f"/api/feedback/{fb.id}/status", json={"status": "archived"}
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "archived"

    async def test_invalid_status(
        self, auth_client: AsyncClient, registry: DatabaseRegistry
    ):
        fb = await create_feedback(registry)
        resp = await auth_client.patch(
            f"/api/feedback/{fb.id}/status", json={"status": "deleted"}
        )
        assert resp.status_code == 422
