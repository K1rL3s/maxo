from unittest.mock import patch

import pytest

from maxo import Bot, Dispatcher
from maxo.fsm import FSMContext, FSMStrategy, State, StateFilter
from maxo.fsm.key_builder import DefaultKeyBuilder, StorageKey
from maxo.fsm.storages.memory import MemoryStorage
from maxo.routing import MaxoUpdate
from maxo.types import BotStarted, User
from tests.constants import BOT_ID, NOW


@pytest.mark.parametrize(
    ("strategy", "chat_id", "user_id"),
    [
        (FSMStrategy.USER_IN_CHAT, -42, 17),
        (FSMStrategy.CHAT, -42, None),
        (FSMStrategy.GLOBAL_USER, None, 17),
    ],
)
async def test_external_context_shares_state_with_handler(
    bot: Bot,
    strategy: FSMStrategy,
    chat_id: int | None,
    user_id: int | None,
) -> None:
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage, fsm_strategy=strategy)
    assert dp.fsm is not None
    pending = State("pending", group_name="Order")

    @dp.bot_started(StateFilter(pending))
    async def confirm(update: BotStarted, state: FSMContext) -> None:
        assert await state.get_data() == {"order_id": 42}
        await state.set_state(State("confirmed", group_name="Order"))
        await state.update_data(sent=True)

    exact = await dp.fsm.get_context(bot=bot, chat_id=-42, user_id=17)
    assert exact.storage is storage
    assert exact.key == StorageKey(bot_id=BOT_ID, chat_id=-42, user_id=17)

    context = await dp.fsm.resolve_context(bot, chat_id, user_id)
    assert context is not None
    await context.set_state(pending)
    await context.set_data({"order_id": 42})

    event = BotStarted(
        chat_id=-42,
        user=User(user_id=17, first_name="Alice", is_bot=False),
        timestamp=NOW,
    )
    await dp.feed_update(MaxoUpdate(update=event), bot)

    resolved = await dp.fsm.resolve_context(bot, -42, 17)
    assert resolved is not None
    assert await resolved.get_state() == "Order:confirmed"
    assert await resolved.get_data() == {"order_id": 42, "sent": True}


async def test_external_context_separates_destinies(bot: Bot) -> None:
    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))
    assert dp.fsm is not None
    default = await dp.fsm.get_context(bot, 0, 0)
    reminder = await dp.fsm.get_context(bot, 0, 0, destiny="reminder")
    await reminder.set_data({"sent": True})

    resolved = await dp.fsm.resolve_context(bot, 0, 0, destiny="reminder")
    assert resolved is not None
    assert await resolved.get_data() == {"sent": True}
    assert await default.get_data() == {}


async def test_missing_coordinates_do_not_resolve_context(bot: Bot) -> None:
    dp = Dispatcher()
    assert dp.fsm is not None
    with patch.object(bot.client, "make_request") as send:
        assert await dp.fsm.resolve_context(bot, chat_id=-42, user_id=None) is None
        assert await dp.fsm.resolve_context(bot, chat_id=None, user_id=17) is None
    send.assert_not_awaited()


def test_disabled_dispatcher_has_no_fsm() -> None:
    assert Dispatcher(disable_fsm=True).fsm is None
