import asyncio
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from maxo import Bot, Ctx
from maxo.dialogs import Dialog, Window
from maxo.dialogs.api.entities import (
    DEFAULT_STACK_ID,
    EVENT_CONTEXT_KEY,
    DialogAction,
    DialogUpdateEvent,
    Stack,
)
from maxo.dialogs.api.exceptions import (
    InvalidStackIdError,
    OutdatedIntent,
    UnknownIntent,
)
from maxo.dialogs.api.internal import (
    CALLBACK_DATA_KEY,
    CONTEXT_KEY,
    PAYLOAD_KEY,
    STACK_KEY,
    STORAGE_KEY,
)
from maxo.dialogs.context.access_validator import DefaultAccessValidator
from maxo.dialogs.context.intent_middleware import (
    FORBIDDEN_STACK_KEY,
    IntentMiddlewareFactory,
    event_context_from_aiogd,
    event_context_from_bot_admin_permissions_changed,
    event_context_from_bot_started,
    event_context_from_callback,
    event_context_from_error,
    event_context_from_message,
    event_context_from_user_added_to_chat,
)
from maxo.dialogs.setup import DialogRegistry
from maxo.dialogs.test_tools.bot_client import FakeBot
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.text import Const
from maxo.enums import ChatType
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.fsm.storages.memory import SimpleEventIsolation
from maxo.omit import Omitted
from maxo.routing.events import ErrorEvent, MaxoUpdate
from maxo.routing.middlewares.fsm_context import FSM_STORAGE_KEY
from maxo.routing.middlewares.update_context import (
    EVENT_FROM_USER_KEY,
    UPDATE_CONTEXT_KEY,
    UpdateContext,
)
from maxo.routing.sentinels import UNHANDLED
from maxo.types import (
    BaseUpdate,
    BotAddedToChat,
    BotAdminPermissionsChanged,
    BotRemovedFromChat,
    BotStarted,
    BotStopped,
    Callback,
    Message,
    MessageBody,
    MessageCallback,
    Recipient,
    UserAddedToChat,
    UserRemovedFromChat,
)
from tests.conftest import bot_info_response, response
from tests.constants import NOW

from .conftest import make_message_created, make_user


class SG(StatesGroup):
    first = State()


def make_ctx(bot: Bot | None = None) -> Ctx:
    return Ctx(
        {
            "bot": bot or FakeBot(),
            FSM_STORAGE_KEY: JsonMemoryStorage(),
            UPDATE_CONTEXT_KEY: UpdateContext(
                chat_id=10,
                user_id=1,
                type=ChatType.DIALOG,
            ),
            EVENT_FROM_USER_KEY: make_user(),
        },
    )


def make_callback(payload: str = "data") -> Callback:
    return Callback(
        callback_id="c",
        user=make_user(),
        timestamp=NOW,
        payload=payload,
    )


def make_message_callback(payload: str = "data") -> MessageCallback:
    return MessageCallback(
        timestamp=NOW,
        message=Message(
            timestamp=NOW,
            recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=10, user_id=1),
            body=MessageBody(mid="m", seq=1),
        ),
        callback=make_callback(payload),
    )


def make_message_callback_without_message(payload: str = "data") -> MessageCallback:
    return MessageCallback(
        timestamp=NOW,
        message=None,
        callback=make_callback(payload),
    )


def make_aiogd_event(
    intent_id: str | None = None,
    stack_id: str | None = DEFAULT_STACK_ID,
) -> DialogUpdateEvent:
    return DialogUpdateEvent(
        user=make_user(),
        recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=10, user_id=1),
        bot=FakeBot(),
        action=DialogAction.UPDATE,
        data={},
        intent_id=intent_id,
        stack_id=stack_id,
    )


def make_bot_started() -> BotStarted:
    return BotStarted(timestamp=NOW, chat_id=10, user=make_user())


def make_bot_stopped() -> BotStopped:
    return BotStopped(timestamp=NOW, chat_id=10, user=make_user())


def make_user_added() -> UserAddedToChat:
    return UserAddedToChat(
        timestamp=NOW,
        chat_id=10,
        user=make_user(),
        is_channel=False,
    )


def make_user_removed() -> UserRemovedFromChat:
    return UserRemovedFromChat(
        timestamp=NOW,
        chat_id=10,
        user=make_user(),
        is_channel=False,
    )


def make_bot_added() -> BotAddedToChat:
    return BotAddedToChat(
        timestamp=NOW,
        chat_id=10,
        user=make_user(),
        is_channel=False,
    )


def make_bot_removed() -> BotRemovedFromChat:
    return BotRemovedFromChat(
        timestamp=NOW,
        chat_id=10,
        user=make_user(),
        is_channel=False,
    )


def make_bot_admin_permissions_changed() -> BotAdminPermissionsChanged:
    return BotAdminPermissionsChanged(
        timestamp=NOW,
        chat_id=10,
        user_id=1,
        bot_id=2,
        is_channel=False,
        is_admin=True,
    )


CHAT_EVENT_HANDLERS = [
    ("process_bot_started", make_bot_started),
    ("process_bot_stopped", make_bot_stopped),
    ("process_user_added_to_chat", make_user_added),
    ("process_user_removed_from_chat", make_user_removed),
    ("process_bot_added_to_chat", make_bot_added),
    ("process_bot_removed_from_chat", make_bot_removed),
    ("process_bot_admin_permissions_changed", make_bot_admin_permissions_changed),
]


def make_isolation() -> SimpleEventIsolation:
    return SimpleEventIsolation(DefaultKeyBuilder(with_destiny=True))


def make_factory() -> IntentMiddlewareFactory:
    registry = DialogRegistry(Dialog(Window(Const("Dialog"), state=SG.first)))
    return IntentMiddlewareFactory(
        registry=registry,
        access_validator=DefaultAccessValidator(),
        events_isolation=make_isolation(),
    )


class TestEventContextBuilders:
    def test_from_bot_started(self) -> None:
        event = BotStarted(timestamp=NOW, chat_id=10, user=make_user())

        context = event_context_from_bot_started(event, make_ctx())

        assert context.chat_type is ChatType.DIALOG
        assert context.chat_id == 10
        assert context.user_id == 1

    def test_from_user_added_to_chat_in_chat(self) -> None:
        event = UserAddedToChat(
            timestamp=NOW,
            chat_id=10,
            user=make_user(),
            is_channel=False,
        )

        context = event_context_from_user_added_to_chat(event, make_ctx())

        assert context.chat_type is ChatType.CHAT

    def test_from_user_added_to_channel(self) -> None:
        event = UserAddedToChat(
            timestamp=NOW,
            chat_id=10,
            user=make_user(),
            is_channel=True,
        )

        context = event_context_from_user_added_to_chat(event, make_ctx())

        assert context.chat_type is ChatType.CHANNEL

    def test_from_aiogd(self) -> None:
        context = event_context_from_aiogd(make_aiogd_event())

        assert context.chat_id == 10
        assert context.user_id == 1

    def test_from_callback(self) -> None:
        context = event_context_from_callback(make_message_callback(), make_ctx())

        assert context.chat_id == 10
        assert context.chat_type is ChatType.DIALOG
        assert context.user_id == 1

    def test_from_callback_without_message(self) -> None:
        event = make_message_callback_without_message()

        context = event_context_from_callback(event, make_ctx())

        assert context.chat_id is None
        assert context.chat_type is None
        assert context.user_id == 1
        assert context.user is event.callback.user

    def test_from_bot_admin_permissions_changed_in_channel(self) -> None:
        event = BotAdminPermissionsChanged(
            timestamp=NOW,
            chat_id=10,
            user_id=3,
            bot_id=2,
            is_channel=True,
            is_admin=False,
        )
        ctx = make_ctx()
        del ctx[EVENT_FROM_USER_KEY]

        context = event_context_from_bot_admin_permissions_changed(event, ctx)

        assert context.chat_id == 10
        assert context.chat_type is ChatType.CHANNEL
        assert context.user_id == 3
        assert context.user is None

    def test_from_bot_admin_permissions_changed_takes_enriched_user(self) -> None:
        ctx = make_ctx()

        context = event_context_from_bot_admin_permissions_changed(
            make_bot_admin_permissions_changed(),
            ctx,
        )

        assert context.chat_type is ChatType.CHAT
        assert context.user is ctx[EVENT_FROM_USER_KEY]


class TestEventContextFromError:
    @pytest.mark.parametrize(
        "make_event",
        [
            make_message_created,
            make_message_callback,
            make_message_callback_without_message,
            make_aiogd_event,
            make_bot_started,
            make_bot_stopped,
            make_user_added,
            make_user_removed,
            make_bot_added,
            make_bot_removed,
            make_bot_admin_permissions_changed,
        ],
        ids=lambda f: f.__name__,
    )
    def test_supported_events(self, make_event: Any) -> None:
        error_event = ErrorEvent(
            exception=ValueError(),
            update=MaxoUpdate(update=make_event()),
        )

        assert event_context_from_error(error_event, make_ctx()) is not None

    def test_unsupported_event(self) -> None:
        error_event = ErrorEvent(
            exception=ValueError(),
            update=MaxoUpdate(update=BaseUpdate()),
        )

        with pytest.raises(ValueError, match="Unsupported event"):
            event_context_from_error(error_event, make_ctx())


class TestIntentMiddlewareFactory:
    @pytest.mark.parametrize("intents", [[], ["newer"]])
    async def test_outdated_intent_releases_stack_lock(
        self,
        intents: list[str],
    ) -> None:
        factory = make_factory()
        ctx = make_ctx()
        event = make_aiogd_event()
        proxy = factory.storage_proxy(
            event_context_from_aiogd(event),
            ctx[FSM_STORAGE_KEY],
        )
        stack = Stack(_id=DEFAULT_STACK_ID)
        context = stack.push(SG.first, {})
        await proxy.save_context(context)
        stack.intents = intents
        await proxy.save_stack(stack)
        event.intent_id = context.id

        with pytest.raises(OutdatedIntent):
            await factory.process_aiogd_update(event, ctx, AsyncMock())

        async with asyncio.timeout(1):
            await proxy.load_stack()
            await proxy.unlock()

    async def test_process_aiogd_update_by_last_intent(self) -> None:
        factory = make_factory()
        ctx = make_ctx()
        event = make_aiogd_event()
        proxy = factory.storage_proxy(
            event_context_from_aiogd(event),
            ctx[FSM_STORAGE_KEY],
        )
        stack = Stack(_id="dialog")
        context = stack.push(SG.first, {"arg": 42})
        await proxy.save_context(context)
        await proxy.save_stack(stack)
        event.intent_id = context.id

        await factory.process_aiogd_update(event, ctx, AsyncMock())

        assert ctx[STACK_KEY].id == "dialog"
        assert ctx[CONTEXT_KEY].start_data == {"arg": 42}
        await ctx[STORAGE_KEY].unlock()

    async def test_load_stack_without_id(self) -> None:
        with pytest.raises(InvalidStackIdError):
            await make_factory().process_aiogd_update(
                make_aiogd_event(stack_id=None),
                make_ctx(),
                AsyncMock(),
            )

    async def test_process_message_loads_default_context(self) -> None:
        ctx = make_ctx()
        next_ = AsyncMock(return_value="ok")

        result = await make_factory().process_message(
            make_message_created(),
            ctx,
            next_,
        )

        assert result == "ok"
        assert ctx[EVENT_CONTEXT_KEY] is not None
        assert ctx[STORAGE_KEY] is not None
        assert ctx[STACK_KEY].id == DEFAULT_STACK_ID
        assert ctx[CONTEXT_KEY] is None

    async def test_process_callback_without_update_context(self) -> None:
        ctx = Ctx({})
        next_ = AsyncMock(return_value="skipped")

        result = await make_factory().process_callback(
            make_message_callback(),
            ctx,
            next_,
        )

        assert result == "skipped"
        assert EVENT_CONTEXT_KEY not in ctx

    async def test_process_callback_stores_payload(self) -> None:
        ctx = make_ctx()
        next_ = AsyncMock(return_value="ok")

        await make_factory().process_callback(
            make_message_callback("plain"),
            ctx,
            next_,
        )

        assert ctx[PAYLOAD_KEY] == "plain"
        assert ctx[CALLBACK_DATA_KEY] == "plain"

    async def test_process_callback_without_message(self) -> None:
        ctx = make_ctx()
        next_ = AsyncMock(return_value="ok")

        result = await make_factory().process_callback(
            make_message_callback_without_message("plain"),
            ctx,
            next_,
        )

        assert result == "ok"
        next_.assert_awaited_once()
        assert ctx[EVENT_CONTEXT_KEY].chat_id is None

    async def test_process_aiogd_update_by_stack(self) -> None:
        ctx = make_ctx()
        next_ = AsyncMock(return_value="ok")

        await make_factory().process_aiogd_update(
            make_aiogd_event(),
            ctx,
            next_,
        )

        assert ctx[STACK_KEY].id == DEFAULT_STACK_ID

    async def test_process_aiogd_update_by_unknown_intent(self) -> None:
        ctx = make_ctx()

        with pytest.raises(UnknownIntent):
            await make_factory().process_aiogd_update(
                make_aiogd_event(intent_id="missing"),
                ctx,
                AsyncMock(),
            )

    @pytest.mark.parametrize(("method", "make_event"), CHAT_EVENT_HANDLERS)
    async def test_process_chat_events(self, method: str, make_event: Any) -> None:
        ctx = make_ctx()
        next_ = AsyncMock(return_value="ok")

        result = await getattr(make_factory(), method)(make_event(), ctx, next_)

        assert result == "ok"
        assert ctx[EVENT_CONTEXT_KEY] is not None
        assert ctx[STORAGE_KEY] is not None
        assert ctx[CONTEXT_KEY] is None

    @pytest.mark.parametrize(("method", "make_event"), CHAT_EVENT_HANDLERS)
    async def test_process_chat_events_without_update_context(
        self,
        method: str,
        make_event: Any,
    ) -> None:
        ctx = Ctx({})
        next_ = AsyncMock(return_value="skipped")

        result = await getattr(make_factory(), method)(make_event(), ctx, next_)

        assert result == "skipped"
        assert EVENT_CONTEXT_KEY not in ctx

    async def test_forbidden_stack_marks_ctx(self) -> None:
        factory = make_factory()
        factory.access_validator = MagicMock(is_allowed=AsyncMock(return_value=False))
        ctx = make_ctx()

        await factory.process_message(make_message_created(), ctx, AsyncMock())

        assert ctx[FORBIDDEN_STACK_KEY] is True
        assert STORAGE_KEY not in ctx

    async def test_forbidden_stack_unhandled_callback_stops_spinner(
        self,
        api_bot: Bot,
        make_request: AsyncMock,
    ) -> None:
        factory = make_factory()
        factory.access_validator = MagicMock(is_allowed=AsyncMock(return_value=False))
        make_request.side_effect = [bot_info_response(), response({"success": True})]
        update = make_message_callback("plain").as_(api_bot)

        result = await factory.process_callback(
            update,
            make_ctx(bot=api_bot),
            AsyncMock(return_value=UNHANDLED),
        )

        assert result is UNHANDLED
        _, answer = [call.args[0] for call in make_request.await_args_list]
        assert (answer.method, answer.url) == ("post", "answers")
        assert answer.query == {"callback_id": "c"}
        assert answer.body["notification"] == ""


class TestErrorPaths:
    async def test_missing_context_releases_stack_lock(self) -> None:
        factory = make_factory()
        ctx = make_ctx()
        event = make_message_created()
        proxy = factory.storage_proxy(
            event_context_from_message(event, ctx),
            ctx[FSM_STORAGE_KEY],
        )
        await proxy.save_stack(Stack(_id=DEFAULT_STACK_ID, intents=["gone"]))

        with pytest.raises(UnknownIntent):
            await factory.process_message(event, ctx, AsyncMock())

        async with asyncio.timeout(1):
            await proxy.load_stack()
            await proxy.unlock()

    async def test_process_aiogd_update_forbidden_stack(self) -> None:
        factory = make_factory()
        factory.access_validator = MagicMock(is_allowed=AsyncMock(return_value=False))
        ctx = make_ctx()
        event = make_aiogd_event()
        proxy = factory.storage_proxy(
            event_context_from_aiogd(event),
            ctx[FSM_STORAGE_KEY],
        )
        stack = Stack(_id=DEFAULT_STACK_ID)
        context = stack.push(SG.first, {})
        await proxy.save_context(context)
        await proxy.save_stack(stack)
        event.intent_id = context.id
        next_ = AsyncMock()

        result = await factory.process_aiogd_update(event, ctx, next_)

        assert result is UNHANDLED
        assert ctx[FORBIDDEN_STACK_KEY] is True
        assert STORAGE_KEY not in ctx
        next_.assert_not_awaited()
        async with asyncio.timeout(1):
            await proxy.load_stack()
            await proxy.unlock()

    async def test_process_callback_without_payload(self) -> None:
        ctx = make_ctx()
        update = make_message_callback()
        update.callback.payload = Omitted()

        await make_factory().process_callback(update, ctx, AsyncMock())

        assert PAYLOAD_KEY not in ctx
        assert ctx[STORAGE_KEY] is not None
