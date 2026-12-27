import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import pytest

from maxo import Ctx
from maxo.dialogs import Dialog, Window
from maxo.dialogs.api.entities import DEFAULT_STACK_ID, AccessSettings, Stack
from maxo.dialogs.api.exceptions import OutdatedIntent, UnknownIntent
from maxo.dialogs.api.internal import CONTEXT_KEY, STACK_KEY, STORAGE_KEY
from maxo.dialogs.context.access_validator import DefaultAccessValidator
from maxo.dialogs.context.intent_middleware import (
    FORBIDDEN_STACK_KEY,
    IntentErrorMiddleware,
)
from maxo.dialogs.context.storage import StorageProxy
from maxo.dialogs.setup import DialogRegistry
from maxo.dialogs.test_tools.bot_client import FakeBot
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.text import Const
from maxo.enums import ChatType
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder, StorageKey
from maxo.fsm.storages.memory import DisabledEventIsolation, SimpleEventIsolation
from maxo.routing.events import ErrorEvent, MaxoUpdate
from maxo.routing.middlewares.fsm_context import FSM_STORAGE_KEY
from maxo.routing.middlewares.update_context import (
    EVENT_FROM_USER_KEY,
    UPDATE_CONTEXT_KEY,
    UpdateContext,
)
from maxo.types import BaseUpdate, BotAdminPermissionsChanged, MessageCreated
from tests.constants import NOW

from .conftest import make_message_created, make_user


class SG(StatesGroup):
    first = State()


class ObserveUnlock(DisabledEventIsolation):
    def __init__(self, reader: StorageProxy) -> None:
        self.reader = reader
        self.snapshots: list[tuple[str | None, object]] = []

    @asynccontextmanager
    async def lock(self, key: StorageKey) -> AsyncIterator[None]:
        yield
        stack = await self.reader.load_stack()
        value = None
        if not stack.empty():
            context = await self.reader.load_context(stack.last_intent_id())
            value = context.dialog_data.get("value")
        self.snapshots.append((stack.last_message_id, value))
        await self.reader.unlock()


@pytest.fixture
def ctx() -> Ctx:
    return Ctx(
        {
            "bot": FakeBot(),
            FSM_STORAGE_KEY: JsonMemoryStorage(),
            UPDATE_CONTEXT_KEY: UpdateContext(
                chat_id=10,
                user_id=1,
                type=ChatType.DIALOG,
            ),
            EVENT_FROM_USER_KEY: make_user(),
        },
    )


@pytest.fixture
def reader(ctx: Ctx) -> StorageProxy:
    return StorageProxy(
        storage=ctx[FSM_STORAGE_KEY],
        events_isolation=DisabledEventIsolation(),
        user_id=1,
        chat_id=10,
        chat_type=ChatType.DIALOG,
        bot=ctx["bot"],
        state_groups={"SG": SG},
    )


@pytest.fixture
def middleware() -> IntentErrorMiddleware:
    return IntentErrorMiddleware(
        registry=DialogRegistry(Dialog(Window(Const("Dialog"), state=SG.first))),
        access_validator=DefaultAccessValidator(),
        events_isolation=DisabledEventIsolation(),
    )


def message_error(error: Exception) -> ErrorEvent[Exception, MessageCreated]:
    return ErrorEvent(exception=error, update=MaxoUpdate(update=make_message_created()))


@pytest.mark.parametrize("stack_empty", [True, False])
async def test_changes_are_visible_when_stack_is_unlocked(
    stack_empty: bool,
    ctx: Ctx,
    reader: StorageProxy,
    middleware: IntentErrorMiddleware,
) -> None:
    isolation = ObserveUnlock(reader)
    middleware.events_isolation = isolation
    if not stack_empty:
        stack = Stack(_id=DEFAULT_STACK_ID)
        await reader.save_context(stack.push(SG.first, {}))
        await reader.save_stack(stack)

    async def handler(ctx: Ctx) -> None:
        assert ctx[STACK_KEY].id == DEFAULT_STACK_ID
        ctx[STACK_KEY].last_message_id = "new"
        context = ctx[CONTEXT_KEY]
        if context is not None:
            context.dialog_data["value"] = "changed"

    await middleware(message_error(ValueError()), ctx, handler)

    assert isolation.snapshots == [("new", None if stack_empty else "changed")]


@pytest.mark.parametrize("missing", [UPDATE_CONTEXT_KEY, EVENT_FROM_USER_KEY])
async def test_skips_incomplete_context(
    ctx: Ctx,
    middleware: IntentErrorMiddleware,
    missing: str,
) -> None:
    del ctx[missing]
    if missing == EVENT_FROM_USER_KEY:
        ctx[UPDATE_CONTEXT_KEY] = UpdateContext(chat_id=10, type=ChatType.CHANNEL)

    result = await middleware(
        message_error(ValueError()),
        ctx,
        AsyncMock(return_value="skipped"),
    )

    assert result == "skipped"
    assert STORAGE_KEY not in ctx


async def test_skips_unsupported_event(
    ctx: Ctx,
    middleware: IntentErrorMiddleware,
) -> None:
    event = ErrorEvent(exception=ValueError(), update=MaxoUpdate(update=BaseUpdate()))

    assert await middleware(event, ctx, AsyncMock(return_value="skipped")) == "skipped"
    assert STORAGE_KEY not in ctx


async def test_broken_stack_drops_remaining_contexts(
    ctx: Ctx,
    middleware: IntentErrorMiddleware,
    reader: StorageProxy,
) -> None:
    stack = Stack(_id=DEFAULT_STACK_ID)
    earlier = stack.push(SG.first, {})
    await reader.save_context(earlier)
    stack.intents.append("missing")
    await reader.save_stack(stack)

    await middleware(message_error(RuntimeError()), ctx, AsyncMock())

    assert ctx[CONTEXT_KEY] is None
    assert (await reader.load_stack()).empty()
    with pytest.raises(UnknownIntent):
        await reader.load_context(earlier.id)


async def test_outdated_intent_loads_its_own_stack(
    ctx: Ctx,
    middleware: IntentErrorMiddleware,
    reader: StorageProxy,
) -> None:
    stack = Stack(_id="other")
    await reader.save_context(stack.push(SG.first, {"arg": 42}))
    await reader.save_stack(stack)

    await middleware(message_error(OutdatedIntent("other", "old")), ctx, AsyncMock())

    assert ctx[STACK_KEY].id == "other"
    assert ctx[CONTEXT_KEY].start_data == {"arg": 42}


async def test_supported_with_user_id_only(
    ctx: Ctx,
    middleware: IntentErrorMiddleware,
) -> None:
    del ctx[EVENT_FROM_USER_KEY]
    update = BotAdminPermissionsChanged(
        timestamp=NOW,
        chat_id=10,
        user_id=1,
        bot_id=2,
        is_channel=False,
        is_admin=True,
    )
    event = ErrorEvent(exception=RuntimeError(), update=MaxoUpdate(update=update))

    await middleware(event, ctx, AsyncMock())

    assert ctx[STORAGE_KEY].user_id == 1
    assert ctx[STACK_KEY].empty()


async def test_error_middleware_marks_forbidden_stack(
    ctx: Ctx,
    middleware: IntentErrorMiddleware,
    reader: StorageProxy,
) -> None:
    ctx[UPDATE_CONTEXT_KEY] = UpdateContext(chat_id=10, user_id=1, type=ChatType.CHAT)
    stack = Stack(_id="restricted")
    context = stack.push(SG.first, {})
    context.access_settings = AccessSettings(user_ids=[2])
    await reader.save_context(context)
    await reader.save_stack(stack)
    event = message_error(OutdatedIntent("restricted", "old"))
    event.event.message.recipient.chat_type = ChatType.CHAT
    isolation = SimpleEventIsolation(DefaultKeyBuilder(with_destiny=True))
    middleware.events_isolation = reader.events_isolation = isolation

    async def handler(ctx: Ctx) -> str:
        assert ctx[FORBIDDEN_STACK_KEY] is True
        assert STACK_KEY not in ctx
        current = await reader.load_stack("restricted")
        await reader.unlock()
        return current.last_intent_id()

    async with asyncio.timeout(1):
        assert await middleware(event, ctx, handler) == context.id


async def test_failed_context_save_keeps_previous_stack(
    ctx: Ctx,
    middleware: IntentErrorMiddleware,
    reader: StorageProxy,
) -> None:
    stack = Stack(_id=DEFAULT_STACK_ID, last_message_id="old")
    await reader.save_context(stack.push(SG.first, {}))
    await reader.save_stack(stack)

    async def handler(ctx: Ctx) -> None:
        ctx[STACK_KEY].last_message_id = "new"
        ctx[CONTEXT_KEY].dialog_data["invalid"] = object()

    with pytest.raises(TypeError, match="not JSON serializable"):
        await middleware(message_error(ValueError()), ctx, handler)

    assert (await reader.load_stack()).last_message_id == "old"
    await reader.unlock()
