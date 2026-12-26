import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from unittest.mock import patch

import pytest
from unihttp.http import HTTPResponse

from maxo import Bot, Ctx, Dispatcher
from maxo.bot import default_client
from maxo.fsm import FSMContext, State, StateFilter
from maxo.fsm.key_builder import StorageKey
from maxo.fsm.storages.memory import MemoryStorage, SimpleEventIsolation
from maxo.routing import MaxoUpdate
from maxo.types import BotAddedToChat, BotStarted, Callback, MessageCallback, User
from tests.constants import BOT_ID, NOW
from tests.factories import make_bot


class ObservedIsolation(SimpleEventIsolation):
    __slots__ = ("keys", "second_attempt")

    def __init__(self) -> None:
        super().__init__()
        self.keys: list[StorageKey] = []
        self.second_attempt = asyncio.Event()

    @asynccontextmanager
    async def lock(self, key: StorageKey) -> AsyncIterator[None]:
        self.keys.append(key)
        if len(self.keys) == 2:
            self.second_attempt.set()
        async with super().lock(key):
            yield


@pytest.fixture
async def fsm_bot() -> AsyncIterator[Bot]:
    profile = HTTPResponse(
        status_code=200,
        data={"user_id": BOT_ID, "first_name": "Test", "is_bot": True},
        headers={},
        cookies={},
        raw_response=None,
    )
    async with default_client() as client:
        with patch.object(client, "make_request", return_value=profile):
            yield make_bot(client=client)


def started(chat_id: int = -42, user_id: int = 17) -> MaxoUpdate[BotStarted]:
    user = User(user_id=user_id, first_name="Test", is_bot=False)
    return MaxoUpdate(update=BotStarted(chat_id=chat_id, user=user, timestamp=NOW))


@pytest.mark.parametrize(("chat_id", "user_id"), [(-42, 17), (0, 0)])
async def test_handler_receives_context_and_initial_state(
    fsm_bot: Bot,
    chat_id: int,
    user_id: int,
) -> None:
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    key = StorageKey(bot_id=BOT_ID, chat_id=chat_id, user_id=user_id)
    await storage.set_state(key, State("ready", "Form"))

    @dp.bot_started()
    async def handle(_: BotStarted, state: FSMContext, ctx: Ctx) -> Ctx:
        assert state is ctx["fsm_context"]
        assert state.storage is ctx["fsm_storage"] is storage
        assert state.key == key
        await state.clear()
        return ctx

    ctx = await dp.feed_update(started(chat_id, user_id), fsm_bot)
    assert ctx["raw_state"] == "Form:ready"
    assert await storage.get_state(key) is None


async def test_incomplete_key_exposes_only_storage(fsm_bot: Bot) -> None:
    storage = MemoryStorage()
    isolation = ObservedIsolation()
    dp = Dispatcher(storage=storage, events_isolation=isolation)

    dp.bot_started.handler(read_context)
    dp.bot_added_to_chat.handler(read_context)
    dp.message_callback.handler(read_context)

    no_bot = started()
    no_user = BotAddedToChat(chat_id=-42, is_channel=True, timestamp=NOW)
    callback = Callback(callback_id="1", timestamp=NOW, user=no_bot.update.user)
    no_chat = MessageCallback(callback=callback, timestamp=NOW)
    for ctx in (
        await dp.feed_update(no_bot),
        await dp.feed_update(MaxoUpdate(update=no_user), fsm_bot),
        await dp.feed_update(MaxoUpdate(update=no_chat), fsm_bot),
    ):
        assert ctx["fsm_storage"] is storage
        assert {"state", "fsm_context", "raw_state"}.isdisjoint(ctx)
    assert isolation.keys == []


async def test_waiting_update_reads_state_after_first_handler_finishes(
    fsm_bot: Bot,
) -> None:
    isolation = ObservedIsolation()
    dp = Dispatcher(events_isolation=isolation)
    entered = asyncio.Event()
    first = State("first", "Form")
    second = State("second", "Form")

    @dp.bot_started(StateFilter(first))
    async def advance(_: BotStarted, state: FSMContext) -> str:
        await state.set_state(second)
        return "advanced"

    @dp.bot_started(StateFilter(second))
    async def finish(_: BotStarted, state: FSMContext) -> str:
        await state.clear()
        return "finished"

    @dp.bot_started()
    async def begin(_: BotStarted, state: FSMContext, raw_state: str | None) -> str:
        assert raw_state is None
        if entered.is_set():
            return "fallback"
        entered.set()
        await isolation.second_attempt.wait()
        await state.set_state(first)
        return "started"

    async with asyncio.timeout(5):
        async with asyncio.TaskGroup() as tasks:
            start = tasks.create_task(dp.feed_update(started(), fsm_bot))
            await entered.wait()
            advance_task = tasks.create_task(dp.feed_update(started(), fsm_bot))

        assert start.result() == "started"
        assert advance_task.result() == "advanced"
        assert await dp.feed_update(started(), fsm_bot) == "finished"
        assert await dp.feed_update(started(), fsm_bot) == "fallback"

    assert isolation.keys == [StorageKey(bot_id=BOT_ID, chat_id=-42, user_id=17)] * 4


async def read_context(_: object, ctx: Ctx) -> Ctx:
    return ctx


async def test_disabled_fsm_adds_no_context_or_lock(fsm_bot: Bot) -> None:
    isolation = ObservedIsolation()
    dp = Dispatcher(disable_fsm=True, events_isolation=isolation)
    dp.bot_started.handler(read_context)

    ctx = await dp.feed_update(started(), fsm_bot)

    assert {"fsm_storage", "state", "fsm_context", "raw_state"}.isdisjoint(ctx)
    assert isolation.keys == []
