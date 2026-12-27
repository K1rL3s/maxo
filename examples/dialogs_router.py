import logging
import os
from time import time
from typing import Any

from maxo import Bot, Dispatcher, Router
from maxo.dialogs import (
    Dialog,
    DialogManager,
    ShowMode,
    StartMode,
    Window,
    setup_dialogs,
)
from maxo.dialogs.widgets.kbd import Back, Next, SwitchTo
from maxo.dialogs.widgets.text import Const, Format, Multi
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.types import MessageCreated


class StartSG(StatesGroup):
    first = State()
    second = State()


async def get_username(**__: Any) -> dict[str, Any]:
    return {"username": "друг"}


async def get_phone(**__: Any) -> dict[str, Any]:
    return {"phone": "+78005553535"}


start_dialog = Dialog(
    Window(
        Multi(Const("Привет,"), Format("{username} {phone}!"), sep=" "),
        Const("Как твои дела?"),
        SwitchTo(Const("Вперёд первый"), id="next", state=StartSG.second),
        Next(Const("Вперёд второй")),
        getter=[get_username, get_phone],
        state=StartSG.first,
    ),
    Window(
        Const("Второе окно"),
        Format("{phone}"),
        SwitchTo(Const("Назад первый"), id="back", state=StartSG.first),
        Back(Const("Назад второй")),
        getter=get_phone,
        state=StartSG.second,
    ),
)


start_router = Router(name=__name__)


@start_router.message_created()
async def start(
    message: MessageCreated,
    dialog_manager: DialogManager,
) -> None:
    await dialog_manager.start(
        state=StartSG.first,
        show_mode=ShowMode.SEND,
        mode=StartMode.RESET_STACK,
        data={"time": time()},
    )


def main() -> None:
    bot = Bot(os.environ["TOKEN"])

    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))

    dp.include(start_router, start_dialog)
    setup_dialogs(dp)

    dp.run_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    main()
