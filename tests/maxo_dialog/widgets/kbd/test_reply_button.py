import pytest

from maxo import Dispatcher
from maxo.dialogs import Dialog, DialogManager, Window, setup_dialogs
from maxo.dialogs.api.exceptions import InvalidKeyboardType
from maxo.dialogs.test_tools import BotClient, MockMessageManager
from maxo.dialogs.test_tools.keyboard import InlineButtonTextLocator
from maxo.dialogs.widgets.input import MessageInput
from maxo.dialogs.widgets.kbd import ReplyButton
from maxo.dialogs.widgets.text import Const, Format
from maxo.enums import ChatType
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.filters import CommandStart
from maxo.routing.signals import AfterStartup, BeforeStartup
from maxo.serialization import get_retort
from maxo.types import MessageButton, MessageCreated


class Survey(StatesGroup):
    question = State()


async def test_reply_button_sends_plain_text_in_private_chat(
    message_manager: MockMessageManager,
) -> None:
    received: list[MessageCreated] = []

    async def start(event: MessageCreated, dialog_manager: DialogManager) -> None:
        await dialog_manager.start(Survey.question)

    async def record(
        event: MessageCreated,
        widget: MessageInput,
        manager: DialogManager,
    ) -> None:
        received.append(event)

    window = Window(
        Const("Продолжить?"),
        ReplyButton(Format("Ответ: {answer}")),
        ReplyButton(Const("Другой ответ"), when="allow_other"),
        MessageInput(record),
        getter={"answer": "Да", "allow_other": False},
        state=Survey.question,
    )
    dp = Dispatcher(key_builder=DefaultKeyBuilder(with_destiny=True))
    dp.include(Dialog(window))
    dp.message_created.handler(start, CommandStart())
    setup_dialogs(dp, message_manager=message_manager)
    client = BotClient(dp)
    await dp.feed_signal(BeforeStartup(), client.bot)
    await dp.feed_signal(AfterStartup(), client.bot)

    await client.send("/start")
    message = message_manager.one_message()
    keyboard = message.body.keyboard
    assert keyboard is not None
    assert get_retort().dump(keyboard) == {
        "buttons": [[{"type": "message", "text": "Ответ: Да"}]],
    }

    locator = InlineButtonTextLocator("Ответ: Да")
    button = locator.find_button(message)
    assert isinstance(button, MessageButton)
    with pytest.raises(ValueError, match="no callback data"):
        await client.click(message, locator)
    await client.send(button.unsafe_text)
    assert [event.text for event in received] == ["Ответ: Да"]
    assert not message_manager.answered_callbacks

    group = BotClient(dp, chat_id=-1, chat_type=ChatType.CHAT, bot=client.bot)
    with pytest.raises(InvalidKeyboardType):
        await group.send("/start")
