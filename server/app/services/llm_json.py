"""Groq JSON completion helper."""

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.exceptions import ApiError
from app.core.logging import logger
from app.core.text import sanitize_required_text
from app.settings import get_settings

GROQ_API_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MAX_RETRIES = 2
GROQ_429_MAX_RETRY_AFTER = 30

# List-price USD per 1M tokens: (uncached input, cached input, output).
_PRICE_PER_M: dict[str, tuple[float, float, float]] = {
    "openai/gpt-oss-120b": (0.15, 0.075, 0.60),
    "openai/gpt-oss-20b": (0.075, 0.0375, 0.30),
}


@dataclass(frozen=True)
class GroqUsage:
    """Token counts split for Groq billing types."""

    prompt_tokens: int
    cached_tokens: int
    uncached_tokens: int
    completion_tokens: int
    reasoning_tokens: int


def _as_nonneg_int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, value)


def parse_groq_usage(usage: object) -> GroqUsage | None:
    """Parse a Groq usage object into billing fields."""
    if not isinstance(usage, dict):
        return None
    prompt = _as_nonneg_int(usage.get("prompt_tokens"))
    completion = _as_nonneg_int(usage.get("completion_tokens"))
    cached = 0
    prompt_details = usage.get("prompt_tokens_details")
    if isinstance(prompt_details, dict):
        cached = _as_nonneg_int(prompt_details.get("cached_tokens"))
    cached = min(cached, prompt)
    reasoning = 0
    completion_details = usage.get("completion_tokens_details")
    if isinstance(completion_details, dict):
        reasoning = _as_nonneg_int(completion_details.get("reasoning_tokens"))
    reasoning = min(reasoning, completion)
    return GroqUsage(
        prompt_tokens=prompt,
        cached_tokens=cached,
        uncached_tokens=prompt - cached,
        completion_tokens=completion,
        reasoning_tokens=reasoning,
    )


def estimate_groq_cost_usd(model: str, usage: GroqUsage) -> float | None:
    """Return a list-price USD estimate, or None for unknown models."""
    prices = _PRICE_PER_M.get(model)
    if prices is None:
        return None
    input_price, cached_price, output_price = prices
    return (
        usage.uncached_tokens * input_price
        + usage.cached_tokens * cached_price
        + usage.completion_tokens * output_price
    ) / 1_000_000


def log_groq_usage(
    *,
    task: str,
    model: str,
    usage: GroqUsage | None,
    usage_present: bool,
    elapsed_ms: float | None = None,
    task_id: str | None = None,
) -> None:
    """Log token usage by billing type without prompt or response text."""
    context: dict[str, Any] = {
        "task": task,
        "model": model,
        "usage_present": usage_present,
    }
    if elapsed_ms is not None:
        context["elapsed_ms"] = round(elapsed_ms, 2)
    if task_id:
        context["task_id"] = task_id
    if usage is not None:
        context.update(
            {
                "prompt_tokens": usage.prompt_tokens,
                "cached_tokens": usage.cached_tokens,
                "uncached_tokens": usage.uncached_tokens,
                "completion_tokens": usage.completion_tokens,
                "reasoning_tokens": usage.reasoning_tokens,
            },
        )
        if usage.reasoning_tokens > 0:
            context["reasoning_forwarded"] = False
        cost = estimate_groq_cost_usd(model, usage)
        if cost is not None:
            context["cost_estimate_usd"] = cost
            context["cost_estimate_note"] = "list_price"
    logger.info("Groq usage", context=context)


def _headers(api_key: str) -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }


def _retry_after_seconds(response: httpx.Response) -> int | None:
    raw = response.headers.get("Retry-After")
    if not raw:
        return None
    try:
        return max(1, int(raw))
    except ValueError:
        return None


def _should_retry_rate_limit_429(response: httpx.Response) -> bool:
    retry_after = _retry_after_seconds(response)
    return retry_after is not None and retry_after <= GROQ_429_MAX_RETRY_AFTER


def _truncate_response_body(response: httpx.Response, limit: int = 500) -> str:
    try:
        return response.text[:limit]
    except httpx.StreamConsumed, UnicodeDecodeError:
        return ""


async def _sleep_for_retry(response: httpx.Response, attempt: int) -> None:
    retry_after = _retry_after_seconds(response)
    delay = retry_after if retry_after is not None else 2**attempt
    await asyncio.sleep(delay)


def _rate_limit_message(response: httpx.Response) -> str:
    retry_after = _retry_after_seconds(response)
    if retry_after is not None:
        return f"Groq rate limit exceeded — try again in ~{retry_after}s"
    return "Groq rate limit exceeded — try again shortly"


def raise_llm_http_error(exc: httpx.HTTPStatusError) -> None:
    """Map Groq HTTP errors to local API errors."""
    status_code = exc.response.status_code
    if status_code in {401, 403}:
        raise ApiError(502, "Invalid Groq API key") from None
    if status_code == 429:
        logger.warning(
            "Groq rate limit exceeded",
            context={
                "status_code": status_code,
                "retry_after": _retry_after_seconds(exc.response),
                "body": _truncate_response_body(exc.response),
            },
        )
        raise ApiError(429, _rate_limit_message(exc.response)) from None
    if status_code >= 500:
        raise ApiError(502, "Groq API unreachable") from None
    logger.error("Groq API request failed", context={"status_code": status_code})
    raise ApiError(502, "Groq API request failed") from None


def _extract_message_content(payload: dict[str, Any]) -> str:
    """Extract generated text from an OpenAI-compatible chat completion."""
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return "{}"
    first = choices[0]
    if not isinstance(first, dict):
        return "{}"
    message = first.get("message")
    if not isinstance(message, dict):
        return "{}"
    content = message.get("content")
    return content if isinstance(content, str) else "{}"


async def complete_json(
    *,
    api_key: str,
    model: str,
    system_prompt: str,
    user_content: str,
    task: str,
    temperature: float = 0.0,
    api_base_url: str = GROQ_API_BASE_URL,
    task_id: str | None = None,
) -> dict[str, Any]:
    """Return a parsed JSON object from a Groq chat completion."""
    cleaned = sanitize_required_text(user_content)
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": cleaned},
        ],
        "temperature": temperature,
        "max_tokens": 1024,
        "response_format": {"type": "json_object"},
    }

    max_attempts = GROQ_MAX_RETRIES + 1
    response: httpx.Response | None = None
    start_time = time.perf_counter()
    for attempt in range(max_attempts):
        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(
                    f"{api_base_url.rstrip('/')}/chat/completions",
                    headers=_headers(api_key),
                    json=payload,
                )
                response.raise_for_status()
            break
        except httpx.HTTPStatusError as exc:
            if (
                exc.response.status_code == 429
                and _should_retry_rate_limit_429(exc.response)
                and attempt < max_attempts - 1
            ):
                logger.warning(
                    "Groq rate limit hit; retrying JSON request",
                    context={
                        "attempt": attempt + 1,
                        "max_attempts": max_attempts,
                        "model": model,
                        "retry_after": _retry_after_seconds(exc.response),
                    },
                )
                await _sleep_for_retry(exc.response, attempt)
                continue
            raise_llm_http_error(exc)
        except httpx.TimeoutException:
            logger.warning("LLM JSON timeout", context={"model": model})
            raise ApiError(504, "AI API timed out") from None
        except httpx.HTTPError as exc:
            logger.error("LLM JSON connection error", error=exc)
            raise ApiError(502, "AI API unreachable") from None

    if response is None:
        raise ApiError(502, "AI API unreachable")

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    body = response.json()
    usage = parse_groq_usage(body.get("usage") if isinstance(body, dict) else None)
    log_groq_usage(
        task=task,
        model=model,
        usage=usage,
        usage_present=usage is not None,
        elapsed_ms=elapsed_ms,
        task_id=task_id,
    )
    raw = _extract_message_content(body if isinstance(body, dict) else {})
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.error("LLM returned invalid JSON", context={"raw": raw[:500]})
        msg = "AI returned invalid JSON"
        raise ApiError(502, msg) from exc

    if not isinstance(parsed, dict):
        msg = "AI JSON root must be an object"
        raise TypeError(msg)
    return parsed


def groq_api_key() -> str | None:
    """Return configured Groq API key, or None if unset."""
    value = get_settings().GROQ_API_KEY
    return value or None
