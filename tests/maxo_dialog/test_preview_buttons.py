from unittest.mock import AsyncMock

import pytest

from maxo import Dispatcher
from maxo.dialogs import Dialog, DialogManager, Window
from maxo.dialogs.api.internal import RawKeyboard
from maxo.dialogs.tools.preview import render_preview_content
from maxo.dialogs.widgets.kbd import (
    Button,
    Cancel,
    Clipboard,
    Keyboard,
    Next,
    RequestContact,
    RequestLocation,
    Row,
    SwitchTo,
    Url,
    WebApp,
)
from maxo.dialogs.widgets.text import Const
from maxo.fsm import State, StatesGroup
from maxo.types import MessageButton


class Preview(StatesGroup):
    main = State()
    details = State()


class Messages(Keyboard):
    async def _render_keyboard(
        self,
        data: dict[str, object],
        manager: DialogManager,
    ) -> RawKeyboard:
        return [[MessageButton(text="Ответить"), MessageButton()]]


@pytest.mark.parametrize("simulate_events", [False, True])
async def test_preview_simulates_only_callback_buttons(simulate_events: bool) -> None:
    clicked = AsyncMock()
    window = Window(
        Const("Меню"),
        Row(
            Button(Const("Выбрать"), id="go", on_click=clicked),
            Clipboard(Const("Копировать"), Const("go")),
            WebApp(Const("Открыть"), Const("app"), payload=Const("go")),
        ),
        Row(
            Url(Const("<Ссылка>"), Const("https://example.com")),
            RequestContact(Const("Контакт")),
            RequestLocation(Const("Геопозиция")),
        ),
        Messages(),
        Row(Next(Const("Дальше")), Cancel(Const("Закрыть"))),
        state=Preview.main,
    )
    dp = Dispatcher()
    dp.include(Dialog(window, Window(Const("Детали"), state=Preview.details)))

    html = await render_preview_content(dp, simulate_events=simulate_events)

    assert clicked.await_count == int(simulate_events)
    assert html.count('class="keyboard-row"') == 4
    assert 'keyboard-button-disabled">Закрыть</span>' in html
    assert ('class="keyboard-button">Дальше</a>' in html) is simulate_events
    for label in (
        "Выбрать",
        "Копировать",
        "Открыть",
        "&lt;Ссылка&gt;",
        "Контакт",
        "Геопозиция",
        "Ответить",
    ):
        assert label in html
    assert "Omitted" not in html


async def test_preview_disables_switch_to_state_without_window() -> None:
    window = Window(
        Const("Меню"),
        SwitchTo(Const("Детали"), id="details", state=Preview.details),
        state=Preview.main,
    )
    dp = Dispatcher()
    dp.include(Dialog(window))

    html = await render_preview_content(dp, simulate_events=True)

    assert 'keyboard-button-disabled">Детали</span>' in html
