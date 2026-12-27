from collections.abc import AsyncIterator, Iterator
from unittest.mock import AsyncMock, patch

import pytest
from unihttp.clients.aiohttp import AiohttpAsyncClient
from unihttp.http import HTTPRequest, HTTPResponse

from maxo import Bot
from maxo.backoff import BackoffConfig
from tests.constants import BOT_ID
from tests.factories import make_bot

FAST_BACKOFF = BackoffConfig(min_delay=0, max_delay=0.01, factor=2, jitter=0)


def response(data: object, status_code: int = 200) -> HTTPResponse[object]:
    return HTTPResponse(
        status_code=status_code,
        data=data,
        headers={},
        cookies={},
        raw_response=None,
    )


@pytest.fixture
def make_request() -> Iterator[AsyncMock]:
    with patch.object(AiohttpAsyncClient, "make_request") as transport:
        yield transport


@pytest.fixture
async def api_bot(make_request: AsyncMock) -> AsyncIterator[Bot]:
    bot = make_bot()
    try:
        yield bot
    finally:
        await bot.close()


def message_data(text: str = "hello") -> dict[str, object]:
    return {
        "timestamp": 1000,
        "body": {"mid": "m1", "seq": 1, "text": text},
        "recipient": {"chat_id": 100, "chat_type": "chat"},
    }


def only_request(make_request: AsyncMock) -> HTTPRequest:
    (request,) = sent_requests(make_request)
    return request


def bot_info_response(name: str = "Test") -> HTTPResponse[object]:
    return response(
        {
            "user_id": BOT_ID,
            "first_name": name,
            "username": "testbot",
            "is_bot": True,
            "last_activity_time": 0,
        },
    )


def sent_requests(make_request: AsyncMock) -> list[HTTPRequest]:
    return [call.args[0] for call in make_request.await_args_list]
