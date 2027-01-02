from datetime import UTC, datetime

import pytest

from maxo import Dispatcher
from maxo.dialogs.test_tools import BotClient
from maxo.enums import ChatType
from maxo.errors import AttributeIsEmptyError
from maxo.omit import is_omitted
from maxo.routing import MaxoUpdate
from maxo.routing.middlewares.update_context import UpdateContext
from maxo.routing.signals import BeforeStartup
from maxo.routing.utils.collect_used_updates import collect_used_updates
from maxo.serialization import get_retort
from maxo.types import (
    MaxUpdate,
    MessageCreated,
    ScheduledMessageCreated,
    ScheduledMessageEdited,
    ScheduledMessageFailed,
    ScheduledMessageRemoved,
    UpdateList,
)


async def test_scheduled_message_events() -> None:
    dp = Dispatcher()
    bot = BotClient(dp).bot
    contexts: list[UpdateContext] = []

    async def collect(event: MaxUpdate, update_context: UpdateContext) -> None:
        contexts.append(update_context)

    dp.scheduled_message_created.handler(collect)
    dp.scheduled_message_edited.handler(collect)
    dp.scheduled_message_removed.handler(collect)
    dp.scheduled_message_failed.handler(collect)
    await dp.feed_signal(BeforeStartup(), bot)
    message = {
        "recipient": {"chat_type": "channel", "chat_id": -10},
        "timestamp": 0,
        "body": {"mid": "scheduled", "seq": 1},
    }
    reference = {"message_id": "scheduled", "chat_id": -10, "user_id": 42}
    events: list[dict[str, object]] = [
        {
            "update_type": "scheduled_message_created",
            "message": {**message, "scheduled_at": 1234},
            "user_locale": "ru",
        },
        {
            "update_type": "scheduled_message_edited",
            "message": {
                **message,
                "sender": {"user_id": 42, "first_name": "A", "is_bot": False},
            },
        },
        {"update_type": "scheduled_message_removed", **reference},
        {"update_type": "scheduled_message_failed", **reference, "reason": 1},
    ]
    assert set(collect_used_updates(dp)) == {event["update_type"] for event in events}
    data = {"updates": [{"timestamp": 0, **event} for event in events]}
    updates = get_retort().load(data, UpdateList).updates
    created, edited, removed, failed = updates
    assert isinstance(created, ScheduledMessageCreated)
    assert created.unsafe_user_locale == "ru"
    assert created.message.unsafe_scheduled_at == datetime.fromtimestamp(1.234, UTC)
    assert isinstance(edited, ScheduledMessageEdited)
    assert is_omitted(edited.message.scheduled_at)
    with pytest.raises(AttributeIsEmptyError):
        _ = edited.message.unsafe_scheduled_at
    assert isinstance(removed, ScheduledMessageRemoved)
    assert removed.message_id == "scheduled"
    assert isinstance(failed, ScheduledMessageFailed)
    assert failed.unsafe_reason == 1
    for update in updates:
        await dp.feed_update(MaxoUpdate(update=update), bot)
    assert created.message.bot is bot
    assert [ctx.chat_id for ctx in contexts] == [-10] * 4
    assert [ctx.user_id for ctx in contexts] == [None, 42, 42, 42]
    assert all(ctx.type is ChatType.CHANNEL for ctx in contexts)
    assert contexts[1].user is edited.message.unsafe_sender


def test_published_message_keeps_scheduled_id() -> None:
    update = get_retort().load(
        {
            "update_type": "message_created",
            "timestamp": 0,
            "message": {
                "recipient": {"chat_type": "channel", "chat_id": -10},
                "timestamp": 0,
                "body": {"mid": "published", "seq": 2},
                "scheduled_mid": "scheduled",
            },
        },
        MessageCreated,
    )
    assert update.message.unsafe_scheduled_mid == "scheduled"
    assert update.message.body.mid == "published"
