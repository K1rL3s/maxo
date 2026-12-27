from unittest.mock import AsyncMock

import pytest

from maxo import Bot
from maxo.enums import ChatType
from maxo.omit import Omittable, Omitted
from maxo.types import (
    CallbackButton,
    Message,
    MessageBody,
    MessageCreated,
    PhotoAttachmentRequest,
    Recipient,
    User,
)
from tests.conftest import message_data, only_request, response
from tests.constants import BOT_ID, NOW

SENDER = User(user_id=5, is_bot=False, first_name="U", last_activity_time=NOW)


@pytest.fixture
def event(api_bot: Bot) -> MessageCreated:
    message = Message(
        timestamp=NOW,
        sender=SENDER,
        recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=10, user_id=BOT_ID),
        body=MessageBody(mid="m1", seq=1, text="hi"),
    )
    return MessageCreated(timestamp=NOW, message=message).as_(api_bot)


def test_chat_id_comes_from_recipient(event: MessageCreated) -> None:
    assert event.chat_id == 10


async def test_delete_message(event: MessageCreated, make_request: AsyncMock) -> None:
    make_request.return_value = response({"success": True})

    result = await event.delete_message()

    request = only_request(make_request)
    assert request.method == "delete"
    assert request.query == {"message_id": "m1"}
    assert result.success


async def test_get_message_by_id(
    event: MessageCreated,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response(message_data("sent"))

    result = await event.get_message_by_id("m2")

    assert only_request(make_request).url == "messages/m2"
    assert result.body.text == "sent"


@pytest.mark.parametrize(
    ("chat_type", "sender", "query"),
    [
        (ChatType.DIALOG, SENDER, {"chat_id": 10, "user_id": 5}),
        (ChatType.CHAT, SENDER, {"chat_id": 10}),
        (ChatType.DIALOG, None, {"chat_id": 10}),
        (ChatType.DIALOG, Omitted(), {"chat_id": 10}),
    ],
)
async def test_send_message_targets_recipient(
    event: MessageCreated,
    make_request: AsyncMock,
    chat_type: ChatType,
    sender: Omittable[User | None],
    query: dict[str, int],
) -> None:
    make_request.return_value = response({"message": message_data("sent")})
    event.message.recipient.chat_type = chat_type
    event.message.sender = sender

    result = await event.send_message("hello")

    assert only_request(make_request).query == query
    assert result.body.text == "sent"
    assert result.bot is event.bot


@pytest.mark.parametrize("method", ["answer", "answer_text", "reply", "reply_text"])
async def test_answer_and_reply(
    event: MessageCreated,
    make_request: AsyncMock,
    method: str,
) -> None:
    make_request.return_value = response({"message": message_data("sent")})

    result = await getattr(event, method)("hello")

    request = only_request(make_request)
    assert request.query == {"chat_id": 10, "user_id": 5}
    assert request.body["text"] == "hello"
    if method in {"reply", "reply_text"}:
        assert request.body["link"] == {"type": "reply", "mid": "m1"}
    else:
        assert request.body["link"] is None
    assert result.body.text == "sent"


async def test_send_media_with_empty_list(
    event: MessageCreated,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": message_data("sent")})

    await event.send_media(media=[], text="caption")

    body = only_request(make_request).body
    assert body["text"] == "caption"
    assert body["attachments"] == []


async def test_edit_message_keeps_text_when_not_given(
    event: MessageCreated,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"success": True})

    result = await event.edit_message()

    request = only_request(make_request)
    assert request.query == {"message_id": "m1"}
    assert request.body["text"] == "hi"
    assert request.body["attachments"] is None
    assert result.success


async def test_edit_message_builds_attachments_for_keyboard(
    event: MessageCreated,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"success": True})

    await event.edit_message(
        text="new",
        keyboard=[[CallbackButton(text="b", payload="p")]],
    )

    body = only_request(make_request).body
    assert body["text"] == "new"
    (keyboard,) = body["attachments"]
    assert keyboard["payload"]["buttons"][0][0]["payload"] == "p"


async def test_send_media_single_media_attachments_request(
    event: MessageCreated,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": message_data("sent")})
    photo = PhotoAttachmentRequest.factory(token="photo_token")  # noqa: S106

    result = await event.send_media(media=photo)

    assert only_request(make_request).body["attachments"] == [
        {"type": "image", "payload": {"token": "photo_token"}},
    ]
    assert result.body.text == "sent"
