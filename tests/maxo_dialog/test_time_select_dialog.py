from datetime import time

from maxo import Dispatcher
from maxo.dialogs import ChatEvent, Dialog, DialogManager, Window, setup_dialogs
from maxo.dialogs.test_tools import BotClient, MockMessageManager
from maxo.dialogs.test_tools.keyboard import InlineButtonDataLocator
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.kbd import ManagedTimeSelect, TimeSelect
from maxo.dialogs.widgets.text import Const
from maxo.fsm.state import State, StatesGroup
from maxo.routing.filters import CommandStart
from maxo.routing.signals import AfterStartup, BeforeStartup
from maxo.types import CallbackButton, MessageCreated


class Clock(StatesGroup):
    select = State()


async def test_time_select_redraws_after_each_click(
    message_manager: MockMessageManager,
) -> None:
    values: list[time | None] = []

    async def record(
        event: ChatEvent,
        counter: ManagedTimeSelect,
        dialog_manager: DialogManager,
        value: time | None,
    ) -> None:
        values.append(value)

    dp = Dispatcher(storage=JsonMemoryStorage())

    @dp.message_created(CommandStart())
    async def start(message: MessageCreated, dialog_manager: DialogManager) -> None:
        await dialog_manager.start(Clock.select)

    clock = TimeSelect("clock", minute_precision=30, on_value_changed=record)
    dp.include(Dialog(Window(Const("Time"), clock, state=Clock.select)))
    setup_dialogs(dp, message_manager=message_manager)
    client = BotClient(dp)
    await dp.feed_signal(BeforeStartup(), client.bot)
    await dp.feed_signal(AfterStartup(), client.bot)

    await client.send("/start")
    message = message_manager.one_message()
    for item, selected in [
        ("m0", {"m0": "[0]"}),
        ("h0", {"h0": "[0]", "m0": "[0]"}),
        ("m30", {"h0": "[0]", "m30": "[30]"}),
    ]:
        message_manager.reset_history()
        locator = InlineButtonDataLocator(f".*clock:{item}")
        callback = await client.click(message, locator)
        message_manager.assert_answered(callback)
        message = message_manager.one_message()
        keyboard = message.body.keyboard
        assert keyboard is not None
        assert {
            button.payload.rsplit(":", 1)[-1]: button.text
            for row in keyboard.buttons
            for button in row
            if isinstance(button, CallbackButton) and button.text.startswith("[")
        } == selected

    assert values == [None, time(0, 0), time(0, 30)]
