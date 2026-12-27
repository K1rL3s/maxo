import asyncio
import logging
import os

from maxo import Bot, Dispatcher, Router
from maxo.dialogs import (
    Dialog,
    DialogManager,
    ShowMode,
    StartMode,
    Window,
    setup_dialogs,
)
from maxo.dialogs.widgets.kbd import Button, ConfirmButton
from maxo.dialogs.widgets.text import Const, Format
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.filters import CommandStart
from maxo.types import MessageCallback, MessageCreated


class SG(StatesGroup):
    main = State()


async def on_pizza(
    callback: MessageCallback,
    widget: ConfirmButton,
    manager: DialogManager,
) -> None:
    manager.middleware_data["order_status"] = "Пицца заказана, жди курьера 🍕"


async def on_pizza_cancel(
    callback: MessageCallback,
    widget: ConfirmButton,
    manager: DialogManager,
) -> None:
    manager.middleware_data["order_status"] = "Заказ пиццы отменён"


async def on_sushi(
    callback: MessageCallback,
    widget: ConfirmButton,
    manager: DialogManager,
) -> None:
    manager.middleware_data["order_status"] = "Роллы заказаны, жди рыбу 🐡"


confirm_dialog = Dialog(
    Window(
        Const("Нажми на любой заказ, чтобы посмотреть работу ConfirmButton"),
        Format(
            "{middleware_data[order_status]}",
            when=lambda data, *_: "order_status" in data.get("middleware_data", {}),
        ),
        ConfirmButton(
            primary_text=Const("🍕 Заказать пиццу"),
            confirm_text=Const("✅ Точно"),
            cancel_text=Const("❌ Передумал"),
            warning_text=Const("🍕 Подтверди заказ пиццы"),
            on_confirm=on_pizza,
            on_cancel=on_pizza_cancel,
            id="pizza",
        ),
        Button(Const("-"), id="empty"),
        ConfirmButton(
            primary_text=Const("🍣 Заказать суши"),
            confirm_text=Const("✅ Точно суши"),
            cancel_text=Const("❌ Передумал, не суши"),
            warning_text=None,
            on_confirm=on_sushi,
            on_cancel=None,
            id="sushi",
        ),
        state=SG.main,
    ),
)

router = Router()


@router.message_created(CommandStart())
async def start(message: MessageCreated, dialog_manager: DialogManager) -> None:
    await dialog_manager.start(
        state=SG.main,
        mode=StartMode.RESET_STACK,
        show_mode=ShowMode.SEND,
    )


async def main() -> None:
    bot = Bot(os.environ["TOKEN"])

    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))

    dp.include(router, confirm_dialog)
    setup_dialogs(dp)

    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    asyncio.run(main())
