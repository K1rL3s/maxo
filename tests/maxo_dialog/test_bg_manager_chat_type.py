import pytest

from maxo import Ctx, Dispatcher
from maxo.dialogs import (
    Dialog,
    DialogManager,
    StartMode,
    Window,
    setup_dialogs,
)
from maxo.dialogs.api.entities import DialogAction, DialogStartEvent
from maxo.dialogs.api.protocols import BgManagerFactory
from maxo.dialogs.test_tools import BotClient, MockMessageManager
from maxo.dialogs.test_tools.bot_client import FakeBot
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.input import MessageInput
from maxo.dialogs.widgets.text import Format
from maxo.enums import ChatType
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.fsm.state import State, StatesGroup
from maxo.fsm.storages.memory import SimpleEventIsolation
from maxo.routing.events import MaxoUpdate
from maxo.routing.middlewares.update_context import (
    EVENT_FROM_USER_KEY,
    UPDATE_CONTEXT_KEY,
    UpdateContextMiddleware,
)
from maxo.routing.signals import AfterStartup, BeforeStartup
from maxo.types import MessageCreated, Recipient, User
from tests.constants import NOW

from .conftest import wait_for_messages


class ChatSG(StatesGroup):
    active = State()


received_texts: list[str] = []


async def on_message(
    message: MessageCreated,
    widget: MessageInput,
    manager: DialogManager,
) -> None:
    text = message.message.body.text
    assert text is not None
    received_texts.append(text)


@pytest.fixture(autouse=True)
def _clear_received() -> None:
    received_texts.clear()


def _fake_user(user_id: int = 100) -> User:
    return User(
        user_id=user_id,
        is_bot=False,
        first_name="Test",
        last_activity_time=NOW,
    )


class TestUpdateContextMiddlewareDialogEvent:
    async def test_sets_event_from_user(self) -> None:
        middleware = UpdateContextMiddleware()
        user = _fake_user(100)
        event = DialogStartEvent(
            action=DialogAction.START,
            data=None,
            new_state=ChatSG.active,
            mode=StartMode.RESET_STACK,
            show_mode=None,
            access_settings=None,
            user=user,
            recipient=Recipient(user_id=100, chat_id=999, chat_type=ChatType.DIALOG),
            bot=FakeBot(),
            intent_id=None,
            stack_id=None,
        )
        captured_ctx = Ctx({})

        async def next_handler(ctx: Ctx) -> None:
            captured_ctx.update(ctx)

        ctx = Ctx({})
        await middleware(MaxoUpdate(update=event), ctx, next_handler)

        assert EVENT_FROM_USER_KEY in captured_ctx
        assert captured_ctx[EVENT_FROM_USER_KEY].user_id == 100

    async def test_sets_update_context_with_chat_id(self) -> None:
        middleware = UpdateContextMiddleware()
        user = _fake_user(100)
        event = DialogStartEvent(
            action=DialogAction.START,
            data=None,
            new_state=ChatSG.active,
            mode=StartMode.RESET_STACK,
            show_mode=None,
            access_settings=None,
            user=user,
            recipient=Recipient(user_id=100, chat_id=999, chat_type=ChatType.DIALOG),
            bot=FakeBot(),
            intent_id=None,
            stack_id=None,
        )
        captured_ctx = Ctx({})

        async def next_handler(ctx: Ctx) -> None:
            captured_ctx.update(ctx)

        ctx = Ctx({})
        await middleware(MaxoUpdate(update=event), ctx, next_handler)

        update_context = captured_ctx[UPDATE_CONTEXT_KEY]
        assert update_context.chat_id == 999
        assert update_context.user_id == 100
        assert update_context.type == ChatType.DIALOG


def _make_dp(
    message_manager: MockMessageManager,
) -> tuple[Dispatcher, BgManagerFactory]:
    key_builder = DefaultKeyBuilder(with_destiny=True)
    event_isolation = SimpleEventIsolation(key_builder=key_builder)
    dp = Dispatcher(
        storage=JsonMemoryStorage(),
        events_isolation=event_isolation,
        key_builder=key_builder,
    )
    dp.include(
        Dialog(
            Window(
                Format("chat active"),
                MessageInput(on_message),
                state=ChatSG.active,
            ),
        ),
    )
    bg_factory = setup_dialogs(
        dp,
        message_manager=message_manager,
        events_isolation=event_isolation,
    )
    return dp, bg_factory


async def test_bg_start_dialog_then_message_handled(
    message_manager: MockMessageManager,
) -> None:
    dp, bg_factory = _make_dp(message_manager)

    user_id = 100
    chat_id = 999
    client = BotClient(dp, user_id=user_id, chat_id=chat_id, chat_type=ChatType.DIALOG)

    await dp.feed_signal(BeforeStartup(), client.bot)
    await dp.feed_signal(AfterStartup(), client.bot)

    bg = bg_factory.bg(client.bot, user_id, chat_id, chat_type=ChatType.DIALOG)
    await bg.start(ChatSG.active, mode=StartMode.RESET_STACK)

    await wait_for_messages(message_manager)

    assert len(message_manager.sent_messages) >= 1
    assert message_manager.sent_messages[0].body.text == "chat active"

    message_manager.reset_history()
    await client.send("hello from user")

    assert received_texts == ["hello from user"]


async def test_bg_start_wrong_chat_type_message_unhandled(
    message_manager: MockMessageManager,
) -> None:
    dp, bg_factory = _make_dp(message_manager)

    user_id = 100
    chat_id = 999
    client = BotClient(dp, user_id=user_id, chat_id=chat_id, chat_type=ChatType.DIALOG)

    await dp.feed_signal(BeforeStartup(), client.bot)
    await dp.feed_signal(AfterStartup(), client.bot)

    bg = bg_factory.bg(client.bot, user_id, chat_id)
    await bg.start(ChatSG.active, mode=StartMode.RESET_STACK)

    await wait_for_messages(message_manager)

    message_manager.reset_history()
    await client.send("hello from user")

    assert received_texts == []
