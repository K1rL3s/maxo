from unittest.mock import patch

from maxo import Bot
from maxo.enums import ChatType
from maxo.methods import (
    DeleteScheduledMessage,
    EditScheduledMessage,
    GetScheduledMessageById,
    GetScheduledMessages,
    SendScheduledMessage,
)
from maxo.types import (
    Message,
    MessageBody,
    MessageCreated,
    Recipient,
    ScheduledMessage,
    ScheduledMessageCreated,
    ScheduledMessageList,
    SendScheduledMessageResult,
    SimpleQueryResult,
    User,
)
from tests.constants import NOW
from tests.factories import make_bot


async def test_scheduled_message_facades() -> None:
    bot = make_bot()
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
    with patch.object(Bot, "call_method") as call:
        call.return_value = SendScheduledMessageResult(message=message)
        for source in (event, post):
            call.reset_mock()
            sent = await source.send_scheduled_message(
                scheduled_at=NOW,
                idempotency_key=key,
                text="Пост",
            )
            assert sent is message
            call.assert_awaited_once_with(
                SendScheduledMessage(
                    chat_id=-10,
                    scheduled_at=NOW,
                    idempotency_key=key,
                    text="Пост",
                ),
            )

        call.return_value = ScheduledMessageList(messages=[message])
        assert (await message.get_scheduled_messages(count=2)).messages == [message]
        call.assert_awaited_with(GetScheduledMessages(chat_id=-10, count=2))

        call.return_value = message
        assert await event.get_scheduled_message_by_id() is message
        call.assert_awaited_with(GetScheduledMessageById(message_id="post"))
        edited = await message.edit_scheduled_message(scheduled_at=NOW, text="Пост")
        assert edited is message
        call.assert_awaited_with(
            EditScheduledMessage(message_id="post", scheduled_at=NOW, text="Пост"),
        )

        call.return_value = SimpleQueryResult(success=True)
        assert (await event.delete_scheduled_message()).success
        call.assert_awaited_with(DeleteScheduledMessage(message_id="post"))


async def test_schedule_in_dialog_without_chat_id() -> None:
    bot = make_bot()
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
    with patch.object(Bot, "call_method") as call:
        call.return_value = SendScheduledMessageResult(message=outgoing)
        for event in (incoming, outgoing, sent):
            call.reset_mock()
            await event.send_scheduled_message(scheduled_at=NOW, text="Напоминание")
            call.assert_awaited_once_with(
                SendScheduledMessage(user_id=42, scheduled_at=NOW, text="Напоминание"),
            )
