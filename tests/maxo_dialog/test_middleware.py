import asyncio

import pytest

from maxo import Dispatcher
from maxo.bot.bot import Bot
from maxo.dialogs import Dialog, DialogManager, StartMode, Window, setup_dialogs
from maxo.dialogs.api.entities import AccessSettings, DialogUpdateEvent
from maxo.dialogs.manager.manager_middleware import BgFactoryMiddleware
from maxo.dialogs.test_tools import MockMessageManager
from maxo.dialogs.test_tools.bot_client import BotClient, FakeBot
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.text import Format
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.fsm.state import State, StatesGroup
from maxo.routing import ErrorEvent
from maxo.routing.ctx import Ctx
from maxo.routing.filters.command import CommandStart
from maxo.routing.interfaces import BaseMiddleware, NextMiddleware
from maxo.types import MessageCreated


class MainSG(StatesGroup):
    start = State()


class MyMiddleware(BaseMiddleware[MessageCreated]):
    async def __call__(
        self,
        update: MessageCreated,
        ctx: Ctx,
        next: NextMiddleware[MessageCreated],
    ) -> None:
        ctx["my_key"] = "my_value"
        await next(ctx)


async def start(message: MessageCreated, dialog_manager: DialogManager) -> None:
    await dialog_manager.start(MainSG.start, mode=StartMode.RESET_STACK)


@pytest.fixture
def dp(message_manager: MockMessageManager) -> Dispatcher:
    dp = Dispatcher(
        storage=JsonMemoryStorage(),
        key_builder=DefaultKeyBuilder(with_destiny=True),
    )
    dp.message_created.handler(start, CommandStart())
    dp.include(
        Dialog(
            Window(
                Format("{middleware_data[my_key]}"),
                state=MainSG.start,
            ),
        ),
    )
    dp.message_created.middleware.outer(MyMiddleware())
    setup_dialogs(dp, message_manager=message_manager)
    return dp


@pytest.fixture
def client(dp: Dispatcher) -> BotClient:
    return BotClient(dp)


@pytest.fixture
def bot() -> Bot:
    return FakeBot()


async def test_middleware(
    bot: Bot,
    message_manager: MockMessageManager,
    client: BotClient,
) -> None:
    await client.send("/start")
    first_message = message_manager.one_message()
    assert first_message.body.text == "my_value"


def test_bg_factory_middleware_registered_once_for_dialog_events() -> None:
    dp = Dispatcher()
    setup_dialogs(dp)

    outer = dp.observers[DialogUpdateEvent].middleware.outer.middlewares
    assert sum(isinstance(m, BgFactoryMiddleware) for m in outer) == 1


@pytest.mark.parametrize("target", ["context", "stack"])
async def test_error_middleware_unlocks_after_save_failure(
    dp: Dispatcher,
    client: BotClient,
    message_manager: MockMessageManager,
    target: str,
) -> None:
    @dp.message_created()
    async def fail(message: MessageCreated) -> None:
        raise RuntimeError

    @dp.exception()
    async def on_error(
        event: ErrorEvent[RuntimeError, MessageCreated],
        dialog_manager: DialogManager,
    ) -> None:
        item = (
            dialog_manager.current_context()
            if target == "context"
            else dialog_manager.current_stack()
        )
        item.access_settings = AccessSettings(user_ids=[], custom=object())

    await client.send("/start")
    with pytest.raises(TypeError, match="not JSON serializable") as exc:
        await client.send("fail")
    assert isinstance(exc.value.__context__, RuntimeError)

    message_manager.reset_history()
    async with asyncio.timeout(1):
        await client.send("/start")
    message_manager.assert_one_message()
