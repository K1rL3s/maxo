import asyncio

from maxo import Dispatcher
from maxo.dialogs import Dialog, DialogManager, StartMode, Window
from maxo.dialogs.tools import render_preview, render_transitions
from maxo.dialogs.widgets.kbd import Cancel, Start, SwitchTo
from maxo.dialogs.widgets.text import Const
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.filters import CommandStart
from maxo.types import MessageCreated


class CatalogSG(StatesGroup):
    main = State()
    detail = State()


class SettingsSG(StatesGroup):
    main = State()


async def on_start(
    message: MessageCreated,
    dialog_manager: DialogManager,
) -> None:
    await dialog_manager.start(CatalogSG.main, mode=StartMode.RESET_STACK)


def make_catalog_dialog() -> Dialog:
    return Dialog(
        Window(
            Const("Каталог"),
            SwitchTo(Const("Подробнее"), id="detail", state=CatalogSG.detail),
            Start(Const("Настройки"), id="settings", state=SettingsSG.main),
            state=CatalogSG.main,
        ),
        Window(
            Const("Детальная страница"),
            SwitchTo(Const("← Назад"), id="back", state=CatalogSG.main),
            state=CatalogSG.detail,
        ),
    )


def make_settings_dialog() -> Dialog:
    return Dialog(
        Window(
            Const("Настройки"),
            Cancel(Const("← Назад")),
            state=SettingsSG.main,
        ),
    )


router = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))
router.message_created.handler(on_start, CommandStart())
router.include(make_catalog_dialog())
router.include(make_settings_dialog())


async def main() -> None:
    await render_preview(router, "preview.html")
    print("HTML-превью сохранено в preview.html")
    render_transitions(router, title="Пример бота", filename="maxo_dialog")
    print("Диаграмма переходов сохранена в maxo_dialog.png")


if __name__ == "__main__":
    asyncio.run(main())
