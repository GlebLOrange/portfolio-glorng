from unittest.mock import AsyncMock, patch

from httpx import AsyncClient


class TestFeedbackRateLimit:
    """Rate limit on POST /api/feedback is 5 requests per 300 seconds."""

    async def test_allows_within_limit(self, client: AsyncClient):
        with patch("app.routers.feedback.notify_admin", new_callable=AsyncMock):
            for _ in range(5):
                resp = await client.post(
                    "/api/feedback",
                    json={
                        "email": "test@example.com",
                        "theme": "Test",
                        "message": "Hello",
                    },
                )
                assert resp.status_code == 201

    async def test_blocks_over_limit(self, client: AsyncClient):
        with patch("app.routers.feedback.notify_admin", new_callable=AsyncMock):
            for _ in range(5):
                await client.post(
                    "/api/feedback",
                    json={
                        "email": "test@example.com",
                        "theme": "Test",
                        "message": "Hello",
                    },
                )

            resp = await client.post(
                "/api/feedback",
                json={
                    "email": "test@example.com",
                    "theme": "Test",
                    "message": "This one should be blocked",
                },
            )
            assert resp.status_code == 429
            assert "Too many requests" in resp.json()["detail"]


class TestRouteTemplateRateLimit:
    """Path-parameter routes share one Redis bucket instead of raw URL paths."""

    async def test_distinct_slugs_share_bucket(self) -> None:
        from types import SimpleNamespace
        from unittest.mock import MagicMock

        from app.core.rate_limit import RateLimiter

        limiter = RateLimiter(requests=2, window=60, fail_open=True)
        seen_keys: list[str] = []

        async def fake_script(*, keys, args):
            seen_keys.append(keys[0])
            return len(seen_keys)

        fake_redis = MagicMock()
        fake_redis.register_script.return_value = fake_script

        def make_request(path: str):
            return SimpleNamespace(
                headers={"x-real-ip": "1.2.3.4"},
                client=SimpleNamespace(host="127.0.0.1"),
                url=SimpleNamespace(path=path),
                scope={"route": SimpleNamespace(path="/api/webhooks/{slug}")},
            )

        with patch("app.core.rate_limit.get_redis_client", return_value=fake_redis):
            await limiter(make_request("/api/webhooks/alpha"))
            await limiter(make_request("/api/webhooks/beta"))

        assert seen_keys == [
            "rl:/api/webhooks/{slug}:1.2.3.4",
            "rl:/api/webhooks/{slug}:1.2.3.4",
        ]
        # Script registered once and cached across calls.
        assert fake_redis.register_script.call_count == 1
