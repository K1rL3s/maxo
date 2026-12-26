from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from unittest.mock import patch

import pytest
from unihttp.http import HTTPResponse

from maxo import Bot, Dispatcher
from maxo.fsm import FSMContext, FSMStrategy, State
from maxo.fsm.key_builder import StorageKey
from maxo.fsm.storages.memory import MemoryStorage, SimpleEventIsolation
from maxo.routing.events import MaxoUpdate
from maxo.routing.middlewares.update_context import UpdateContext
from maxo.types import BotAddedToChat, Callback, MessageCallback, MessageRemoved, User
from tests.constants import BOT_ID, NOW
from tests.factories import make_bot


@pytest.fixture
async def bot() -> AsyncIterator[Bot]:
    bot = make_bot()
    response = HTTPResponse(
        status_code=200,
        headers={},
        cookies={},
        raw_response=None,
        data={"user_id": BOT_ID, "first_name": "Bot", "is_bot": True},
    )
    with patch.object(bot.client, "make_request", return_value=response):
        async with bot:
            yield bot


class ObservedIsolation(SimpleEventIsolation):
    active_key: StorageKey | None = None

    @asynccontextmanager
    async def lock(self, key: StorageKey) -> AsyncIterator[None]:
        async with super().lock(key):
            self.active_key = key
            try:
                yield
            finally:
                self.active_key = None


@pytest.mark.parametrize(
    ("strategy", "expected_key"),
    [
        (FSMStrategy.USER_IN_CHAT, StorageKey(BOT_ID, -42, 17)),
        (FSMStrategy.CHAT, StorageKey(BOT_ID, -42, -42)),
        (FSMStrategy.GLOBAL_USER, StorageKey(BOT_ID, 17, 17)),
    ],
)
async def test_strategy_scopes_state_data_and_lock(
    bot: Bot,
    strategy: FSMStrategy,
    expected_key: StorageKey,
) -> None:
    storage = MemoryStorage()
    await storage.set_state(expected_key, State("name", "Form"))
    await storage.set_data(expected_key, {"name": "Ada"})
    isolation = ObservedIsolation()
    dp = Dispatcher(storage=storage, fsm_strategy=strategy, events_isolation=isolation)

    @dp.message_removed()
    async def handle(
        update: MessageRemoved,
        update_context: UpdateContext,
        state: FSMContext,
        raw_state: str | None,
    ) -> tuple[str | None, object]:
        assert update_context.chat_id == update.chat_id
        assert update_context.user_id == update.user_id
        assert isolation.active_key == state.key
        if raw_state is not None:
            assert state.key == expected_key
        return raw_state, await state.get_value("name")

    async def dispatch(chat_id: int, user_id: int) -> object:
        event = MessageRemoved(
            chat_id=chat_id,
            user_id=user_id,
            timestamp=NOW,
            message_id="1",
        )
        return await dp.feed_update(MaxoUpdate(update=event), bot)

    saved = ("Form:name", "Ada")
    empty = (None, None)
    assert await dispatch(-42, 17) == saved
    assert await dispatch(-42, 18) == (saved if strategy is FSMStrategy.CHAT else empty)
    assert await dispatch(-43, 17) == (
        saved if strategy is FSMStrategy.GLOBAL_USER else empty
    )
    assert await dispatch(-43, 18) == empty


@pytest.mark.parametrize(
    ("strategy", "chat_key", "user_key"),
    [
        (FSMStrategy.USER_IN_CHAT, None, None),
        (FSMStrategy.CHAT, StorageKey(BOT_ID, -42, -42), None),
        (FSMStrategy.GLOBAL_USER, None, StorageKey(BOT_ID, 0, 0)),
    ],
)
async def test_strategy_requires_only_its_own_ids(
    bot: Bot,
    strategy: FSMStrategy,
    chat_key: StorageKey | None,
    user_key: StorageKey | None,
) -> None:
    dp = Dispatcher(fsm_strategy=strategy)

    async def read_key(
        update: BotAddedToChat | MessageCallback,
        state: FSMContext | None = None,
    ) -> StorageKey | None:
        return state.key if state else None

    dp.bot_added_to_chat.handler(read_key)
    dp.message_callback.handler(read_key)
    added = BotAddedToChat(chat_id=-42, is_channel=True, timestamp=NOW)
    callback = MessageCallback(
        callback=Callback(
            callback_id="1",
            timestamp=NOW,
            user=User(user_id=0, first_name="User", is_bot=False),
        ),
        timestamp=NOW,
    )
    assert await dp.feed_update(MaxoUpdate(update=added), bot) == chat_key
    assert await dp.feed_update(MaxoUpdate(update=callback), bot) == user_key
