import asyncio
import dataclasses
import logging
import os

from maxo import Bot, Ctx, Dispatcher
from maxo.dialogs import (
    Dialog,
    DialogManager,
    StartMode,
    Window,
    setup_dialogs,
)
from maxo.dialogs.api.protocols import CancelEventProcessing
from maxo.dialogs.utils import remove_intent_id
from maxo.dialogs.widgets.kbd import Button, Row, SwitchTo
from maxo.dialogs.widgets.text import Const, Format
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.filters import CommandStart
from maxo.types import BotStarted, MessageCallback, MessageCreated


class ParallelDialog(Dialog):
    async def _callback_handler(
        self,
        callback: MessageCallback,
        ctx: Ctx,
        dialog_manager: DialogManager,
    ) -> None:
        old_context = dialog_manager.current_context()
        _, payload = remove_intent_id(callback.callback.unsafe_payload)

        cleaned_callback = dataclasses.replace(callback.callback, payload=payload)
        cleaned_event = dataclasses.replace(callback, callback=cleaned_callback)

        window = await self._current_window(dialog_manager)
        try:
            processed = await window.process_callback(
                cleaned_event,
                self,
                dialog_manager,
            )
        except CancelEventProcessing:
            processed = False

        async with asyncio.TaskGroup() as tasks:
            _ = tasks.create_task(dialog_manager.answer_callback())
            if self._need_refresh(processed, old_context, dialog_manager):
                _ = tasks.create_task(dialog_manager.show())


class DialogSG(StatesGroup):
    A = State()
    B = State()


async def on_ping(
    callback: MessageCallback,
    button: Button,
    dialog_manager: DialogManager,
) -> None:
    pongs = dialog_manager.dialog_data.get("pongs", 0)
    dialog_manager.dialog_data["pongs"] = pongs + 1


dialog = ParallelDialog(
    Window(
        Const("Окно A"),
        Format(
            "Нажатий: {dialog_data[pongs]}",
            when=lambda data, *_: "pongs" in data.get("dialog_data", {}),
        ),
        Row(
            Button(Const("Пинг"), id="ping", on_click=on_ping),
            SwitchTo(Const("Окно Б"), id="to_b", state=DialogSG.B),
        ),
        state=DialogSG.A,
    ),
    Window(
        Const("Окно Б"),
        SwitchTo(Const("Окно A"), id="to_a", state=DialogSG.A),
        state=DialogSG.B,
    ),
)


dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))


async def start(_: MessageCreated | BotStarted, dialog_manager: DialogManager) -> None:
    await dialog_manager.start(DialogSG.A, mode=StartMode.RESET_STACK)


dp.message_created.handler(start, CommandStart())
dp.bot_started.handler(start)


def main() -> None:
    logging.basicConfig(level=logging.DEBUG)

    bot = Bot(os.environ["TOKEN"])

    dp.include(dialog)
    setup_dialogs(dp)
    dp.run_polling(bot)


if __name__ == "__main__":
    main()
