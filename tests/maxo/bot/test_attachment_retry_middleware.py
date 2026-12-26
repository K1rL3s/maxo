import asyncio
from collections.abc import AsyncIterator
from itertools import pairwise
from time import monotonic
from unittest.mock import AsyncMock

import pytest
from unihttp.http import HTTPRequest, HTTPResponse

from maxo import Bot
from maxo.bot import UploadConfig
from maxo.bot.middlewares import is_attachment_not_ready
from maxo.errors.api import (
    MaxBotApiError,
    MaxBotBadRequestError,
    MaxBotForbiddenError,
    MaxBotTooManyRequestsError,
    raise_api_error,
)
from tests.conftest import message_data, response
from tests.factories import make_bot
from tests.maxo.conftest import RETRY_BACKOFF

NOT_READY_CODE = "attachment.not.ready"


def not_ready_error() -> MaxBotBadRequestError:
    return MaxBotBadRequestError(
        NOT_READY_CODE,
        "",
        "cannot process attachment",
    )


def other_bad_request() -> MaxBotBadRequestError:
    return MaxBotBadRequestError(
        "proto.payload",
        "",
        "Must be only one file attachment in message",
    )


def test_is_attachment_not_ready_by_code() -> None:
    assert is_attachment_not_ready(not_ready_error()) is True


def test_is_attachment_not_ready_by_message() -> None:
    error = MaxBotBadRequestError("", "", "something not.processed yet")
    assert is_attachment_not_ready(error) is True


def test_is_attachment_not_ready_from_real_api_payload() -> None:
    payload = {
        "error_code": "proto.payload",
        "error_data": NOT_READY_CODE,
        "message": "cannot process attachment",
    }
    with pytest.raises(MaxBotBadRequestError) as exc_info:
        raise_api_error(400, payload)

    assert is_attachment_not_ready(exc_info.value) is True


def test_is_attachment_not_ready_false_for_other() -> None:
    assert is_attachment_not_ready(other_bad_request()) is False


@pytest.fixture
async def retry_bot(make_request: AsyncMock) -> AsyncIterator[Bot]:
    bot = make_bot(
        upload_config=UploadConfig(
            not_ready_max_retries=3,
            not_ready_backoff=RETRY_BACKOFF,
        ),
    )
    try:
        yield bot
    finally:
        await bot.close()


@pytest.mark.parametrize("failures", [0, 2])
async def test_sends_until_ready(
    retry_bot: Bot,
    make_request: AsyncMock,
    failures: int,
) -> None:
    attempts: list[float] = []

    async def send(request: HTTPRequest) -> HTTPResponse[object]:
        attempts.append(monotonic())
        assert request.url == "messages"
        assert request.body["text"] == "hello"
        if len(attempts) <= failures:
            return response({"error_code": NOT_READY_CODE}, 400)
        return response({"message": message_data("sent")})

    make_request.side_effect = send
    async with asyncio.timeout(2):
        result = await retry_bot.send_message(chat_id=100, text="hello")

    assert result.message.body.text == "sent"
    assert len(attempts) == failures + 1
    for start, end in pairwise(attempts):
        assert end - start >= RETRY_BACKOFF.min_delay


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (400, MaxBotBadRequestError),
        (403, MaxBotForbiddenError),
        (429, MaxBotTooManyRequestsError),
    ],
)
async def test_does_not_retry_other_errors(
    retry_bot: Bot,
    make_request: AsyncMock,
    status: int,
    error: type[MaxBotApiError],
) -> None:
    make_request.return_value = response({"error_code": "proto.payload"}, status)

    with pytest.raises(error, match=r"proto\.payload"):
        await retry_bot.send_message(chat_id=100, text="hello")

    make_request.assert_awaited_once()


async def test_raises_after_exhausting_retries(
    retry_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.side_effect = [response({"error_code": NOT_READY_CODE}, 400)] * 4

    async with asyncio.timeout(2):
        with pytest.raises(MaxBotBadRequestError, match=NOT_READY_CODE):
            await retry_bot.send_message(chat_id=100, text="hello")

    assert make_request.await_count == 4
