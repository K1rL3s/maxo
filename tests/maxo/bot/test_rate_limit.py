import asyncio
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, call, patch

import pytest
from unihttp.clients.base import BaseAsyncClient
from unihttp.http import HTTPRequest, HTTPResponse

from maxo import Bot
from maxo.backoff import BackoffConfig
from maxo.bot import default_client
from maxo.bot.middlewares import RateLimitRetryMiddleware
from maxo.errors import (
    MaxBotForbiddenError,
    MaxBotTimeoutError,
    MaxBotTooManyRequestsError,
)
from tests.constants import NOW, TOKEN


@pytest.fixture
async def client() -> AsyncIterator[BaseAsyncClient]:
    async with default_client() as client:
        yield client


def _response(
    status: int,
    data: object,
    retry_after: str | None = None,
) -> HTTPResponse[object]:
    return HTTPResponse(
        status_code=status,
        data=data,
        headers={} if retry_after is None else {"rEtRy-AfTeR": retry_after},
        cookies={},
        raw_response=None,
    )


@pytest.mark.parametrize(
    ("retry", "hint"),
    [(None, "17"), (RateLimitRetryMiddleware(max_retries=0), None)],
)
async def test_retry_after_without_retrying(
    client: BaseAsyncClient,
    retry: RateLimitRetryMiddleware | None,
    hint: str | None,
) -> None:
    bot = Bot(TOKEN, client=client, middleware=[retry] if retry else None)
    response = _response(429, {"code": "busy"}, hint)
    with (
        patch.object(client, "make_request", return_value=response) as send,
        pytest.raises(MaxBotTooManyRequestsError) as caught,
    ):
        await bot.get_my_info()
    send.assert_awaited_once()
    assert caught.value.retry_after == hint
    assert caught.value.raw_data is response.data
    assert caught.value.status_code == 429


@pytest.mark.parametrize(
    "date",
    [
        "Thu, 01 Jan 2026 00:00:09 GMT",
        "Thursday, 01-Jan-26 00:00:09 GMT",
        "Thu Jan  1 00:00:09 2026",
    ],
)
async def test_retries_message_with_seconds_and_http_date(
    client: BaseAsyncClient,
    date: str,
) -> None:
    bot = Bot(TOKEN, client=client, middleware=[RateLimitRetryMiddleware()])
    message = {
        "timestamp": 0,
        "body": {"mid": "m", "seq": 1, "text": "Hi"},
        "recipient": {"chat_type": "chat", "chat_id": -42},
    }
    responses = [
        _response(429, {}, " 17 "),
        _response(429, {}, date),
        _response(200, {"message": message}),
    ]
    with (
        patch.object(client, "make_request", side_effect=responses) as send,
        patch("maxo.bot.middlewares.rate_limit.datetime") as clock,
        patch("asyncio.sleep") as sleep,
    ):
        clock.now.return_value = NOW
        result = await bot.send_message(chat_id=-42, text="Hi")

    assert result.message.body.mid == "m"
    assert sleep.await_args_list == [call(17), call(9)]
    queries = [args.args[0].query for args in send.await_args_list]
    assert queries == [{"chat_id": -42}] * 3


@pytest.mark.parametrize(
    "hint",
    [
        None,
        "-1",
        "1.5",
        "Sun, 06 Nov 1994 08:49:37 GMT",
        "Thu, 01 Jan 2099 00:00:00 GMT, 5",
        "Thu, 31 Feb 2099 00:00:00 GMT",
    ],
)
async def test_backoff_is_bounded_and_preserves_last_error(
    client: BaseAsyncClient,
    hint: str | None,
) -> None:
    retry = RateLimitRetryMiddleware(
        max_retries=2,
        backoff_config=BackoffConfig(min_delay=1, max_delay=5, factor=2, jitter=0),
    )
    bot = Bot(TOKEN, client=client, middleware=[retry])
    responses = [_response(429, {"message": str(i)}, hint) for i in range(3)]
    with (
        patch.object(client, "make_request", side_effect=responses),
        patch("asyncio.sleep") as sleep,
        pytest.raises(MaxBotTooManyRequestsError) as caught,
    ):
        await bot.get_my_info()
    assert sleep.await_args_list == [call(1), call(2)]
    assert caught.value.raw_data is responses[-1].data


async def test_too_long_hint_never_retries_early(client: BaseAsyncClient) -> None:
    bot = Bot(TOKEN, client=client, middleware=[RateLimitRetryMiddleware()])
    response = _response(429, {}, "61")
    with (
        patch.object(client, "make_request", return_value=response) as send,
        patch("asyncio.sleep") as sleep,
        pytest.raises(MaxBotTooManyRequestsError),
    ):
        await bot.get_my_info()
    send.assert_awaited_once()
    sleep.assert_not_awaited()


async def test_cancellation_during_delay_stops_retries(client: BaseAsyncClient) -> None:
    bot = Bot(TOKEN, client=client, middleware=[RateLimitRetryMiddleware()])
    response = _response(429, {}, "0")
    with (
        patch.object(client, "make_request", return_value=response) as send,
        patch("asyncio.sleep", side_effect=asyncio.CancelledError) as sleep,
        pytest.raises(asyncio.CancelledError),
    ):
        await bot.get_my_info()
    sleep.assert_awaited_once_with(0)
    send.assert_awaited_once()


async def test_other_failures_are_not_retried(client: BaseAsyncClient) -> None:
    bot = Bot(TOKEN, client=client, middleware=[RateLimitRetryMiddleware()])
    failures = [_response(403, {}), TimeoutError()]
    with patch.object(client, "make_request", side_effect=failures):
        with pytest.raises(MaxBotForbiddenError):
            await bot.get_my_info()
        with pytest.raises(MaxBotTimeoutError):
            await bot.get_my_info()


@pytest.mark.parametrize(
    ("url", "file", "form", "raw", "body"),
    [
        ("https://cdn.invalid/file", {}, {}, None, {}),
        ("//cdn.invalid/file", {}, {}, None, {}),
        ("file", {"f": b"x"}, {}, None, {}),
        ("form", {}, {"key": "value"}, None, {}),
        ("raw", {}, {}, b"data", {}),
        ("stream", {}, {}, None, iter([b"chunk"])),
    ],
)
async def test_external_requests_and_non_json_bodies_are_not_replayed(
    url: str,
    file: dict[str, bytes],
    form: dict[str, str],
    raw: bytes | None,
    body: object,
) -> None:
    request = HTTPRequest(
        url=url,
        method="POST",
        header={},
        path={},
        query={},
        body=body,
        file=file,
        form=form,
        raw=raw,
    )
    send = AsyncMock(side_effect=MaxBotTooManyRequestsError("", "", ""))
    with pytest.raises(MaxBotTooManyRequestsError):
        await RateLimitRetryMiddleware().handle(request, send)
    send.assert_awaited_once()


def test_negative_retry_limit_is_rejected() -> None:
    with pytest.raises(ValueError, match="max_retries"):
        RateLimitRetryMiddleware(max_retries=-1)
