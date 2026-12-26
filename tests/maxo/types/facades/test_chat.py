from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from maxo import Bot
from maxo.enums import MessageLinkType, TextFormat
from maxo.omit import Omittable, Omitted
from maxo.types import (
    CallbackButton,
    MessageRemoved,
    NewMessageLink,
    PhotoAttachmentRequest,
    VideoAttachmentRequest,
)
from tests.conftest import message_data, only_request, response
from tests.constants import NOW


@pytest.fixture
def event(api_bot: Bot) -> MessageRemoved:
    return MessageRemoved(
        timestamp=NOW,
        chat_id=12345,
        message_id="m1",
        user_id=1,
    ).as_(api_bot)


async def test_get_chat(event: MessageRemoved, make_request: AsyncMock) -> None:
    make_request.return_value = response(
        {
            "chat_id": 12345,
            "type": "chat",
            "status": "active",
            "last_event_time": 1000,
            "participants_count": 2,
            "is_public": False,
        },
    )

    chat = await event.get_chat()

    assert chat.chat_id == 12345
    assert only_request(make_request).url == "chats/12345"


async def test_leave_chat(event: MessageRemoved, make_request: AsyncMock) -> None:
    make_request.return_value = response({"success": True})

    result = await event.leave_chat()

    request = only_request(make_request)
    assert (request.method, request.url) == ("delete", "chats/12345/members/me")
    assert result.success


@pytest.mark.parametrize(
    ("count", "marker", "user_ids", "query"),
    [
        (50, Omitted(), Omitted(), {"count": 50}),
        (100, 555, [1, 2, 3], {"count": 100, "marker": 555, "user_ids": "1,2,3"}),
    ],
)
async def test_get_members_with_options(
    event: MessageRemoved,
    make_request: AsyncMock,
    count: int,
    marker: Omittable[int],
    user_ids: Omittable[list[int]],
    query: dict[str, object],
) -> None:
    make_request.return_value = response({"members": [], "marker": 999})

    result = await event.get_members(count=count, marker=marker, user_ids=user_ids)

    request = only_request(make_request)
    assert request.url == "chats/12345/members"
    assert request.query == query
    assert result.marker == 999


async def test_get_messages_no_params(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"messages": [message_data()]})

    result = await event.get_messages()

    request = only_request(make_request)
    assert request.url == "messages"
    assert request.query == {"chat_id": 12345}
    assert result.messages[0].body.text == "hello"
    assert result.messages[0].bot is event.bot


async def test_get_messages_with_datetime_params(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"messages": []})

    await event.get_messages(from_=NOW, to=datetime(2026, 1, 31, tzinfo=UTC))

    assert only_request(make_request).query == {
        "chat_id": 12345,
        "from": 1767225600000,
        "to": 1769817600000,
    }


async def test_get_messages_with_message_ids(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"messages": []})

    await event.get_messages(message_ids=["mid1", "mid2", "mid3"])

    assert only_request(make_request).query == {
        "chat_id": 12345,
        "message_ids": "mid1,mid2,mid3",
    }


async def test_send_message_minimal(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": message_data("sent")})

    result = await event.send_message(text="Hello")

    request = only_request(make_request)
    assert request.query == {"chat_id": 12345}
    assert request.body == {
        "text": "Hello",
        "attachments": [],
        "link": None,
        "notify": True,
        "format": None,
    }
    assert result.body.text == "sent"
    assert result.bot is event.bot


async def test_send_message_with_all_params(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": message_data()})

    await event.send_message(
        text="Hello World",
        link=NewMessageLink(mid="m1", type=MessageLinkType.FORWARD),
        notify=False,
        format=TextFormat.MARKDOWN,
        disable_link_preview=True,
        keyboard=[[CallbackButton(text="View", payload="open")]],
        media=[PhotoAttachmentRequest.factory(url="https://example.test/photo")],
        attachments=[VideoAttachmentRequest.factory("video")],
    )

    request = only_request(make_request)
    assert request.query == {"chat_id": 12345, "disable_link_preview": "true"}
    assert request.body["text"] == "Hello World"
    assert request.body["link"] == {"type": "forward", "mid": "m1"}
    assert request.body["format"] == "markdown"
    assert request.body["notify"] is False
    video, keyboard, photo = request.body["attachments"]
    assert video == {"type": "video", "payload": {"token": "video"}}
    assert keyboard["type"] == "inline_keyboard"
    assert keyboard["payload"]["buttons"][0][0]["payload"] == "open"
    assert photo == {"type": "image", "payload": {"url": "https://example.test/photo"}}


async def test_send_message_with_keyboard_only(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": message_data()})

    await event.send_message(
        text="With keyboard",
        keyboard=[[CallbackButton(text="View", payload="open")]],
    )

    (keyboard,) = only_request(make_request).body["attachments"]
    assert keyboard["payload"]["buttons"] == [
        [{"text": "View", "type": "callback", "payload": "open"}],
    ]


async def test_get_messages_with_time_bounds(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"messages": []})

    await event.get_messages(after=NOW, before=datetime(2026, 1, 31, tzinfo=UTC))

    assert only_request(make_request).query == {
        "chat_id": 12345,
        "after": 1767225600000,
        "before": 1769817600000,
    }


async def test_get_messages_keeps_positional_order(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"messages": []})

    await event.get_messages(20)

    assert only_request(make_request).query == {"chat_id": 12345, "count": 20}


async def test_get_messages_with_keyword_count(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"messages": []})

    await event.get_messages(count=20)

    assert only_request(make_request).query == {"chat_id": 12345, "count": 20}


async def test_get_members_no_params(
    event: MessageRemoved,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"members": []})

    await event.get_members()

    request = only_request(make_request)
    assert request.url == "chats/12345/members"
    assert request.query == {}
