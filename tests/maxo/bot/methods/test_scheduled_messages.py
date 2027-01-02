from datetime import UTC, datetime
from unittest.mock import patch

import pytest

from maxo.bot.defaults import BotDefaults, apply_defaults
from maxo.enums import TextFormat
from maxo.errors import MaxBotBadRequestError
from maxo.methods import (
    DeleteScheduledMessage,
    EditScheduledMessage,
    GetScheduledMessageById,
    GetScheduledMessages,
    SendScheduledMessage,
)
from maxo.serialization import get_retort
from maxo.types import (
    NewScheduledMessageBody,
    ScheduledMessage,
    ScheduledMessageList,
    SendScheduledMessageResult,
    SimpleQueryResult,
)
from tests.factories import make_bot

from .conftest import response

WHEN = datetime(2027, 1, 1, 0, 0, 0, 123000, tzinfo=UTC)
WHEN_MS = 1_798_761_600_123
KEY = "abcdef01-2345-4678-9123-456789abcdef"
MESSAGE = {
    "recipient": {"chat_type": "chat", "chat_id": -10},
    "timestamp": 0,
    "body": {"mid": "scheduled", "seq": 1, "text": "Пост"},
    "scheduled_at": WHEN_MS,
    "sender": {
        "user_id": 42,
        "first_name": "Бот",
        "is_bot": True,
        "username": "test_bot",
        "last_activity_time": 0,
        "name": "Бот",
    },
}


async def test_send_scheduled_message() -> None:
    bot = make_bot(
        defaults=BotDefaults(text_format=TextFormat.HTML, disable_link_preview=True),
    )
    method = SendScheduledMessage(
        chat_id=-10,
        idempotency_key=KEY,
        scheduled_at=WHEN,
        text="Пост",
    )
    try:
        with patch.object(
            bot.client,
            "make_request",
            return_value=response({"message": MESSAGE}),
        ) as send:
            result = await bot.call_method(method)
    finally:
        await bot.close()
    send.assert_awaited_once()
    request = send.await_args_list[0].args[0]
    assert (request.method, request.url) == ("post", "scheduled-messages")
    assert request.header["Idempotency-key"] == KEY
    assert request.header["Authorization"] == bot.token
    assert request.query == {"chat_id": -10, "disable_link_preview": "true"}
    assert request.body == {
        "text": "Пост",
        "scheduled_at": WHEN_MS,
        "format": "html",
        "link": None,
        "attachments": None,
    }
    assert isinstance(result, SendScheduledMessageResult)
    assert result.message.bot is bot
    assert result.message.unsafe_scheduled_at == WHEN
    assert result.message.unsafe_body.mid == "scheduled"
    assert get_retort().dump(result.message.unsafe_sender) == MESSAGE["sender"]


def test_scheduled_message_explicit_values() -> None:
    defaults = BotDefaults(text_format=TextFormat.HTML, disable_link_preview=True)
    retort = get_retort()
    method = SendScheduledMessage(
        user_id=42,
        scheduled_at=WHEN,
        format=None,
        notify=False,
        disable_link_preview=False,
    )
    request = apply_defaults(method, defaults).build_http_request(retort)
    assert not request.header
    assert request.query == {"user_id": 42, "disable_link_preview": "false"}
    assert request.body["format"] is None
    assert request.body["notify"] is False
    body = retort.dump(NewScheduledMessageBody(scheduled_at=WHEN, text="Пост"))
    assert body["text"] == "Пост"
    assert "format" not in body
    assert body["scheduled_at"] == WHEN_MS


def test_get_scheduled_messages() -> None:
    retort = get_retort()
    method = GetScheduledMessages(message_ids=["one", "two"])
    request = method.build_http_request(retort)
    assert (request.method, request.url) == ("get", "scheduled-messages")
    assert request.query == {"message_ids": "one,two"}
    result = method.make_response(response({"messages": [None, MESSAGE]}), retort)
    assert isinstance(result, ScheduledMessageList)
    assert result.messages[0] is None
    message = result.messages[1]
    assert message is not None
    assert message.unsafe_scheduled_at == WHEN

    by_chat = GetScheduledMessages(chat_id=-10, count=10, after=WHEN, before=WHEN)
    assert by_chat.build_http_request(retort).query == {
        "chat_id": -10,
        "count": 10,
        "after": WHEN_MS,
        "before": WHEN_MS,
    }


def test_get_scheduled_message_by_id() -> None:
    retort = get_retort()
    method = GetScheduledMessageById(message_id="scheduled")
    request = method.build_http_request(retort)
    assert (request.method, request.url) == ("get", "scheduled-messages/scheduled")
    assert not request.query
    message = method.make_response(response(MESSAGE), retort)
    assert isinstance(message, ScheduledMessage)
    assert message.unsafe_body.mid == "scheduled"


def test_edit_scheduled_message() -> None:
    defaults = BotDefaults(text_format=TextFormat.MARKDOWN)
    retort = get_retort()
    method = EditScheduledMessage(
        message_id="old",
        scheduled_at=WHEN,
        attachments=[],
        text="Пост",
    )
    request = apply_defaults(method, defaults).build_http_request(retort)
    assert (request.method, request.url) == ("put", "scheduled-messages")
    assert request.query == {"message_id": "old"}
    assert request.body["attachments"] == []
    assert request.body["text"] == "Пост"
    assert request.body["format"] == "markdown"
    assert request.body["scheduled_at"] == WHEN_MS
    message = method.make_response(response(MESSAGE), retort)
    assert isinstance(message, ScheduledMessage)
    assert message.unsafe_body.mid == "scheduled"


def test_delete_scheduled_message() -> None:
    retort = get_retort()
    method = DeleteScheduledMessage(message_id="scheduled")
    request = method.build_http_request(retort)
    assert (request.method, request.url) == ("delete", "scheduled-messages")
    assert request.query == {"message_id": "scheduled"}
    result = method.make_response(response({"success": True}), retort)
    assert isinstance(result, SimpleQueryResult)
    assert result.success


def test_edit_scheduled_message_requires_content() -> None:
    with pytest.raises(ValueError, match="text, attachments или link"):
        EditScheduledMessage(message_id="old", scheduled_at=WHEN)


def test_edit_scheduled_message_error_with_http_200() -> None:
    method = EditScheduledMessage(message_id="old", scheduled_at=WHEN, text="Пост")
    data = {"code": "empty.response.body", "message": "Not found response body"}
    with pytest.raises(MaxBotBadRequestError) as error:
        method.validate_response(response(data))
    assert error.value.code == "empty.response.body"
    assert error.value.raw_data == data


def test_edit_rechecks_content_before_building_request() -> None:
    method = EditScheduledMessage(
        message_id="old",
        scheduled_at=WHEN,
        format=None,
        text="Пост",
    )
    method.text = None
    with pytest.raises(ValueError, match="text, attachments или link"):
        method.build_http_request(get_retort())
