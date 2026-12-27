import asyncio

from maxo import Dispatcher
from maxo.dialogs import Dialog, DialogManager, StartMode, Window, setup_dialogs
from maxo.dialogs.test_tools import BotClient, MockMessageManager
from maxo.dialogs.test_tools.keyboard import InlineButtonTextLocator
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.kbd import Back, Button
from maxo.dialogs.widgets.text import Const
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.filters import CommandStart
from maxo.routing.signals import (
    AfterShutdown,
    AfterStartup,
    BeforeShutdown,
    BeforeStartup,
)
from maxo.types import MessageCallback, MessageCreated


class MenuSG(StatesGroup):
    main = State()
    detail = State()


async def on_detail(
    callback: MessageCallback,
    button: Button,
    manager: DialogManager,
) -> None:
    await manager.switch_to(MenuSG.detail)


async def start_handler(
    message: MessageCreated,
    dialog_manager: DialogManager,
) -> None:
    await dialog_manager.start(MenuSG.main, mode=StartMode.RESET_STACK)


def make_dialog() -> Dialog:
    return Dialog(
        Window(
            Const("Главное меню"),
            Button(Const("Подробнее"), id="detail", on_click=on_detail),
            state=MenuSG.main,
        ),
        Window(
            Const("Детальная страница"),
            Back(),
            state=MenuSG.detail,
        ),
    )


async def main() -> None:
    dp = Dispatcher(
        storage=JsonMemoryStorage(),
        key_builder=DefaultKeyBuilder(with_destiny=True),
    )
    dp.message_created.handler(start_handler, CommandStart())
    dp.include(make_dialog())
    messages = MockMessageManager()
    setup_dialogs(dp, message_manager=messages)
    client = BotClient(dp)

    await dp.feed_signal(BeforeStartup(), client.bot)
    await dp.feed_signal(AfterStartup(), client.bot)
    try:
        await client.send("/start")
        menu = messages.one_message()
        if menu.body.text != "Главное меню":
            raise AssertionError(f"Unexpected text: {menu.body.text!r}")
        print("Главное меню открыто")

        messages.reset_history()
        callback_id = await client.click(menu, InlineButtonTextLocator("Подробнее"))
        messages.assert_answered(callback_id)
        detail = messages.one_message()
        if detail.body.text != "Детальная страница":
            raise AssertionError(f"Unexpected text: {detail.body.text!r}")
        print("Переход по кнопке выполнен, бот ответил на колбэк")
    finally:
        await dp.feed_signal(BeforeShutdown(), client.bot)
        await dp.feed_signal(AfterShutdown(), client.bot)


if __name__ == "__main__":
    asyncio.run(main())
