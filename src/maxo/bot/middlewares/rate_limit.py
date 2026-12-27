import asyncio
import re
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlsplit

from unihttp.http import HTTPRequest, HTTPResponse
from unihttp.middlewares import AsyncHandler, AsyncMiddleware

from maxo.backoff import Backoff, BackoffConfig
from maxo.errors import MaxBotTooManyRequestsError

_DEFAULT_BACKOFF = BackoffConfig(min_delay=1, max_delay=60, factor=2, jitter=0.1)
_HTTP_DATE = re.compile(
    r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d\d [A-Z][a-z]{2} \d{4} \d\d:\d\d:\d\d GMT"
    r"|(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), "
    r"\d\d-[A-Z][a-z]{2}-\d\d \d\d:\d\d:\d\d GMT"
    r"|(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) [A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d \d{4}",
    re.ASCII,
)


class RateLimitRetryMiddleware(AsyncMiddleware):
    __slots__ = ("_backoff_config", "_max_retries")

    def __init__(
        self,
        max_retries: int = 3,
        backoff_config: BackoffConfig = _DEFAULT_BACKOFF,
    ) -> None:
        if max_retries < 0:
            raise ValueError("`max_retries` should not be negative")
        self._max_retries = max_retries
        self._backoff_config = backoff_config

    async def handle(
        self,
        request: HTTPRequest,
        next_handler: AsyncHandler,
    ) -> HTTPResponse[Any]:
        url = urlsplit(request.url)
        if (
            url.scheme
            or url.netloc
            or request.file
            or request.form
            or request.raw is not None
            or not isinstance(request.body, dict | list | None)
        ):
            return await next_handler(request)

        backoff = Backoff(self._backoff_config)
        while True:
            try:
                return await next_handler(request)
            except MaxBotTooManyRequestsError as error:
                if backoff.counter >= self._max_retries:
                    raise
                delay = _retry_after_seconds(error.retry_after)
                if delay is not None and delay > backoff.max_delay:
                    raise
                backoff.next()
                await asyncio.sleep(backoff.current_delay if delay is None else delay)


def _retry_after_seconds(value: str | None) -> float | None:
    if value is None:
        return None

    value = value.strip()
    if value.isascii() and value.isdecimal():
        return float(value)
    if not _HTTP_DATE.fullmatch(value):
        return None
    try:
        retry_at = parsedate_to_datetime(value)
    except (ValueError, OverflowError):
        return None
    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=UTC)
    delay = (retry_at - datetime.now(UTC)).total_seconds()
    return delay if delay > 0 else None
