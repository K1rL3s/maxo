from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, patch

import pytest

from maxo import Bot
from maxo.enums import ChatType
from maxo.errors import AttributeIsEmptyError
from maxo.serialization import get_retort
from maxo.types import (
    Message,
    MessageBody,
    MessageCreated,
    Recipient,
    ScheduledMessage,
    ScheduledMessageCreated,
    User,
)
from tests.constants import NOW
from tests.factories import make_bot
from tests.maxo.bot.methods.conftest import response


async def test_scheduled_message_facades(
    transport: tuple[Bot, AsyncMock],
) -> None:
    bot, send = transport
    message = ScheduledMessage(
        recipient=Recipient(chat_type=ChatType.CHANNEL, chat_id=-10),
        timestamp=NOW,
        body=MessageBody(mid="post", seq=1),
        scheduled_at=NOW,
    ).as_(bot)
    event = ScheduledMessageCreated(timestamp=NOW, message=message).as_(bot)
    post = Message(
        recipient=message.recipient,
        timestamp=NOW,
        body=MessageBody(mid="published", seq=2),
    ).as_(bot)
    key = "abcdef01-2345-4678-9123-456789abcdef"
    data = get_retort().dump(message)
    send.return_value = response({"message": data})
    for source in (event, post):
        send.reset_mock()
        sent = await source.send_scheduled_message(
            scheduled_at=NOW,
            idempotency_key=key,
            text="Пост",
        )
        assert sent == message
        assert sent.bot is bot
        send.assert_awaited_once()
        request = send.await_args_list[0].args[0]
        assert request.query == {"chat_id": -10}
        assert request.header["Idempotency-key"] == key
        assert request.body["text"] == "Пост"

    send.return_value = response({"messages": [data]})
    listed = await message.get_scheduled_messages(count=2)
    assert listed.messages == [message]
    assert listed.messages[0] is not None
    assert listed.messages[0].bot is bot
    assert send.await_args_list[-1].args[0].query == {"chat_id": -10, "count": 2}

    send.return_value = response(data)
    assert await event.get_scheduled_message_by_id() == message
    assert send.await_args_list[-1].args[0].url == "scheduled-messages/post"
    edited = await message.edit_scheduled_message(scheduled_at=NOW, text="Пост")
    assert edited == message
    edit = send.await_args_list[-1].args[0]
    assert edit.method == "put"
    assert edit.query == {"message_id": "post"}
    assert edit.body["text"] == "Пост"

    send.return_value = response({"success": True})
    assert (await event.delete_scheduled_message()).success
    delete = send.await_args_list[-1].args[0]
    assert delete.method == "delete"
    assert delete.query == {"message_id": "post"}


async def test_schedule_in_dialog_without_chat_id(
    transport: tuple[Bot, AsyncMock],
) -> None:
    bot, send = transport
    incoming = MessageCreated(
        timestamp=NOW,
        message=Message(
            recipient=Recipient(chat_type=ChatType.DIALOG, user_id=100),
            sender=User(user_id=42, first_name="Аня", is_bot=False),
            timestamp=NOW,
            body=MessageBody(mid="incoming", seq=1),
        ),
    ).as_(bot)
    outgoing = ScheduledMessage(
        recipient=Recipient(chat_type=ChatType.DIALOG, user_id=42),
        timestamp=NOW,
    ).as_(bot)
    sent = Message(
        recipient=outgoing.recipient,
        sender=User(user_id=100, first_name="Бот", is_bot=True),
        timestamp=NOW,
        body=MessageBody(mid="sent", seq=2),
    ).as_(bot)
    send.return_value = response({"message": get_retort().dump(outgoing)})
    for event in (incoming, outgoing, sent):
        send.reset_mock()
        await event.send_scheduled_message(scheduled_at=NOW, text="Напоминание")
        send.assert_awaited_once()
        assert send.await_args_list[0].args[0].query == {"user_id": 42}

    send.reset_mock()
    with pytest.raises(AttributeIsEmptyError):
        await incoming.get_scheduled_messages()
    send.assert_not_awaited()


@pytest.fixture
async def transport() -> AsyncIterator[tuple[Bot, AsyncMock]]:
    bot = make_bot()
    try:
        with patch.object(bot.client, "make_request", new_callable=AsyncMock) as send:
            yield bot, send
    finally:
        await bot.close()
