from unittest.mock import AsyncMock, MagicMock

import pytest

from maxo import Dispatcher
from maxo.dialogs import Dialog, DialogManager, Window, setup_dialogs
from maxo.dialogs.api.entities import Context
from maxo.dialogs.api.exceptions import UnregisteredWindowError
from maxo.dialogs.api.protocols import CancelEventProcessing
from maxo.dialogs.test_tools import BotClient, MockMessageManager
from maxo.dialogs.test_tools.keyboard import InlineButtonTextLocator
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.input import MessageInput
from maxo.dialogs.widgets.kbd import Button
from maxo.dialogs.widgets.text import Const, Format
from maxo.enums import ChatType
from maxo.fsm.state import State, StatesGroup
from maxo.routing.filters import CommandStart
from maxo.routing.signals import AfterStartup, BeforeStartup
from maxo.types import MessageCallback, MessageCreated


class MainSG(StatesGroup):
    start = State()


def test_register() -> None:
    dialog = Dialog(
        Window(
            Format("stub"),
            state=MainSG.start,
        ),
    )

    dp = Dispatcher()
    dp.include(dialog)
    setup_dialogs(dp)


def test_name_state_group() -> None:
    dialog = Dialog(
        Window(
            Format("stub"),
            state=MainSG.start,
        ),
    )
    assert dialog.name == "MainSG"


def test_name_explicit() -> None:
    dialog = Dialog(
        Window(
            Format("stub"),
            state=MainSG.start,
        ),
        name="FooDialog",
    )
    assert dialog.name == "FooDialog"


class OtherSG(StatesGroup):
    start = State()


def make_dialog() -> Dialog:
    return Dialog(Window(Format("stub"), state=MainSG.start))


def make_manager(state: State = MainSG.start) -> MagicMock:
    context = Context(
        _intent_id="i",
        _stack_id="s",
        state=state,
        start_data={},
        widget_data={},
        dialog_data={},
    )
    manager = MagicMock()
    manager.current_context = MagicMock(return_value=context)
    manager.switch_to = AsyncMock()
    return manager


def test_dialog_without_windows() -> None:
    with pytest.raises(ValueError, match="at least one window"):
        Dialog()


def test_windows_from_different_groups() -> None:
    with pytest.raises(ValueError, match="same StatesGroup"):
        Dialog(
            Window(Format("a"), state=MainSG.start),
            Window(Format("b"), state=OtherSG.start),
        )


def test_duplicate_window_state() -> None:
    with pytest.raises(ValueError, match="Multiple windows"):
        Dialog(
            Window(Format("a"), state=MainSG.start),
            Window(Format("b"), state=MainSG.start),
        )


def test_include_is_forbidden() -> None:
    with pytest.raises(TypeError, match="cannot include routers"):
        make_dialog().include(Dispatcher())


async def test_current_window_for_unknown_state() -> None:
    dialog = make_dialog()

    with pytest.raises(UnregisteredWindowError, match="No window found"):
        await dialog.render(make_manager(OtherSG.start))


async def test_process_start_uses_first_state() -> None:
    dialog = make_dialog()
    manager = make_manager()

    await dialog.process_start(manager, start_data={})

    manager.switch_to.assert_awaited_once_with(MainSG.start)


async def test_process_start_calls_on_start() -> None:
    on_start = AsyncMock()
    dialog = Dialog(Window(Format("stub"), state=MainSG.start), on_start=on_start)

    await dialog.process_start(make_manager(), start_data={"a": 1})

    on_start.assert_awaited_once()


async def test_process_close_calls_on_close() -> None:
    on_close = AsyncMock()
    dialog = Dialog(Window(Format("stub"), state=MainSG.start), on_close=on_close)

    await dialog.process_close("result", make_manager())

    on_close.assert_awaited_once()


@pytest.mark.parametrize(
    ("action", "chat_type"),
    [
        ("cancel", ChatType.DIALOG),
        ("cancel", ChatType.CHAT),
        ("callback", ChatType.DIALOG),
        ("switch", ChatType.DIALOG),
        ("close", ChatType.DIALOG),
    ],
)
async def test_refresh_after_input(action: str, chat_type: ChatType) -> None:
    processed = []

    async def start(update: MessageCreated, dialog_manager: DialogManager) -> None:
        await dialog_manager.start(MainSG.start)

    async def handle(
        event: MessageCreated | MessageCallback,
        widget: MessageInput | Button,
        manager: DialogManager,
    ) -> None:
        processed.append(type(event))
        if action == "switch":
            await manager.start(OtherSG.start)
        elif action == "close":
            await manager.done()
        else:
            raise CancelEventProcessing

    dp = Dispatcher(storage=JsonMemoryStorage())
    dp.message_created.handler(start, CommandStart())
    dp.include(
        Dialog(
            Window(
                Const("stub"),
                Button(Const("press"), id="press", on_click=handle),
                MessageInput(handle),
                state=MainSG.start,
            ),
        ),
        Dialog(Window(Const("other"), state=OtherSG.start)),
    )
    messages = MockMessageManager()
    setup_dialogs(dp, message_manager=messages)
    client = BotClient(dp, chat_type=chat_type)
    await dp.feed_signal(BeforeStartup(), client.bot)
    await dp.feed_signal(AfterStartup(), client.bot)
    await client.send("/start")
    first = messages.one_message()
    messages.reset_history()

    if action == "callback":
        callback_id = await client.click(first, InlineButtonTextLocator("press"))
        messages.assert_answered(callback_id)
        assert processed == [MessageCallback]
    else:
        await client.send(action)
        assert processed == [MessageCreated]

    if chat_type == ChatType.CHAT:
        assert messages.sent_messages == []
    elif action == "close":
        closed = messages.one_message()
        assert closed.body.mid == first.body.mid
        assert not closed.body.reply_markup
    elif action == "switch":
        assert messages.one_message().body.text == "other"
    else:
        assert messages.one_message().body.text == "stub"
