import asyncio
import logging
import os
from contextlib import suppress
from typing import TYPE_CHECKING

from maxo import Bot, Dispatcher
from maxo.dialogs import DialogManager, ShowMode, StartMode, setup_dialogs
from maxo.dialogs.api.exceptions import UnknownIntent
from maxo.errors import MaxBotApiError
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.events import ErrorEvent
from maxo.routing.filters import CommandStart, ExceptionTypeFilter
from maxo.types import MessageCallback, MessageCreated

if TYPE_CHECKING or __package__:
    from .bot_dialogs import DIALOGS, states
else:
    from bot_dialogs import DIALOGS, states

logger = logging.getLogger(__name__)


async def start(message: MessageCreated, dialog_manager: DialogManager) -> None:
    await dialog_manager.start(
        states.Main.MAIN,
        mode=StartMode.RESET_STACK,
        show_mode=ShowMode.SEND,
    )


async def on_unknown_intent(
    event: ErrorEvent[UnknownIntent, MessageCreated | MessageCallback],
    dialog_manager: DialogManager,
) -> None:
    logger.error("Restarting dialog: %s", event.exception)
    notice = "The dialog has expired. Returning to the main menu."
    if isinstance(event.event, MessageCallback):
        await event.event.callback_answer(notification=notice)
        if event.event.message is None:
            return
        with suppress(MaxBotApiError):
            await event.event.delete_message()
    else:
        await event.event.answer_text(notice)
    await dialog_manager.start(
        states.Main.MAIN,
        mode=StartMode.RESET_STACK,
        show_mode=ShowMode.SEND,
    )


def setup_dp() -> Dispatcher:
    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))
    dp.message_created.handler(start, CommandStart())
    dp.error.handler(on_unknown_intent, ExceptionTypeFilter(UnknownIntent))
    dp.include(*DIALOGS)
    setup_dialogs(dp)
    return dp


async def main() -> None:
    bot = Bot(token=os.environ["TOKEN"])
    dp = setup_dp()
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    asyncio.run(main())
