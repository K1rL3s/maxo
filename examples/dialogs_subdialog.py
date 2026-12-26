import logging
import os

from maxo import Bot, Dispatcher
from maxo.dialogs import (
    Dialog,
    DialogManager,
    StartMode,
    Window,
    setup_dialogs,
)
from maxo.dialogs.widgets.kbd import Cancel, Start
from maxo.dialogs.widgets.text import Const
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.filters import CommandStart
from maxo.types import MessageCreated


class MainSG(StatesGroup):
    menu = State()


class SettingsSG(StatesGroup):
    menu = State()


main_dialog = Dialog(
    Window(
        Const("Главное меню"),
        Start(Const("Настройки"), id="settings", state=SettingsSG.menu),
        state=MainSG.menu,
    ),
)

settings_dialog = Dialog(
    Window(
        Const("Настройки. Здесь можно что-то настроить."),
        Cancel(Const("← Назад")),
        state=SettingsSG.menu,
    ),
)


def main() -> None:
    logging.basicConfig(level=logging.DEBUG)
    bot = Bot(os.environ["TOKEN"])
    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))

    @dp.message_created(CommandStart())
    async def start(_: MessageCreated, dialog_manager: DialogManager) -> None:
        await dialog_manager.start(MainSG.menu, mode=StartMode.RESET_STACK)

    dp.include(main_dialog, settings_dialog)
    setup_dialogs(dp)
    dp.run_polling(bot)


if __name__ == "__main__":
    main()
