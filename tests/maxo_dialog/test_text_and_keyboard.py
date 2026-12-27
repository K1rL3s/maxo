from typing import cast

from maxo.dialogs import Dialog, Window
from maxo.dialogs.api.protocols import DialogManager
from maxo.dialogs.widgets.kbd import Button, Clipboard, Group, Select, Url, WebApp
from maxo.dialogs.widgets.text import Const, Format, Multi
from maxo.fsm import State, StatesGroup
from maxo.types import (
    Callback,
    CallbackButton,
    LinkButton,
    MessageCallback,
    OpenAppButton,
    User,
)
from tests.constants import NOW

from .conftest import DummyManager


class SG(StatesGroup):
    first = State()


async def test_text_rendering_and_combinators() -> None:
    manager = dialog_manager()

    assert await Const("Hello").render_text({}, manager) == "Hello"
    assert await Format("Hello, {name}!").render_text({"name": "Tishka"}, manager) == (
        "Hello, Tishka!"
    )
    assert await (Const("Hello") + " " + Const("world")).render_text({}, manager) == (
        "Hello world"
    )
    assert await (Const("A") | Const("B")).render_text({}, manager) == "A"
    assert (
        await Multi(Const("A"), Const(""), Const("B"), sep=" ").render_text(
            {},
            manager,
        )
        == "A B"
    )


async def test_format_preview_mode_uses_stub_data() -> None:
    manager = dialog_manager(preview=True)

    assert await Format("Hello, {name:>5}!").render_text({"name": "X"}, manager) == (
        "Hello,     X!"
    )


async def test_keyboard_rendering_and_callback_routing() -> None:
    manager = dialog_manager()
    button = Button(Const("Click"), id="btn")
    url = Url(Const("Open"), Const("https://example.com"))
    web_app = WebApp(Const("App"), Const("bot"))
    clipboard = Clipboard(Const("Copy"), Const("payload"))
    group = Group(button, url, web_app, clipboard)
    custom = Select[str](Const("Item"), id="custom", items=["42"], item_id_getter=str)
    dialog = Dialog(Window(Const("Test"), group, custom, state=SG.first))

    keyboard = await button.render_keyboard({}, manager)
    assert isinstance(keyboard[0][0], CallbackButton)
    assert keyboard[0][0].payload == "btn"

    url_keyboard = await url.render_keyboard({}, manager)
    assert isinstance(url_keyboard[0][0], LinkButton)

    web_app_keyboard = await web_app.render_keyboard({}, manager)
    assert isinstance(web_app_keyboard[0][0], OpenAppButton)

    group_keyboard = await group.render_keyboard({}, manager)
    assert len(group_keyboard) == 4

    assert custom.callback_prefix() == "custom:"
    options = await custom.render_keyboard({}, manager)
    option = options[0][0]
    assert isinstance(option, CallbackButton)
    assert option.payload == "custom:42"

    callback = MessageCallback(
        callback=Callback(
            callback_id="cb",
            timestamp=NOW,
            user=User(
                user_id=1,
                first_name="Alice",
                is_bot=False,
                last_activity_time=NOW,
            ),
            payload="custom",
        ),
        timestamp=NOW,
    )
    assert await custom.process_callback(callback, dialog, manager) is False


def dialog_manager(*, preview: bool = False) -> DialogManager:
    return cast(DialogManager, DummyManager(preview=preview))
