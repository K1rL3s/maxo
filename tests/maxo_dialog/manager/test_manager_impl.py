from collections.abc import Awaitable, Callable
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from maxo import Ctx, Dispatcher
from maxo.dialogs import Dialog, Window
from maxo.dialogs.api.entities import (
    DEFAULT_STACK_ID,
    EVENT_CONTEXT_KEY,
    Context,
    DialogStartEvent,
    EventContext,
    LaunchMode,
    MediaId,
    OldMessage,
    ShowMode,
    Stack,
    StartMode,
)
from maxo.dialogs.api.exceptions import (
    IncorrectBackgroundError,
    InvalidKeyboardType,
    NoContextError,
)
from maxo.dialogs.api.internal import (
    CONTEXT_KEY,
    EVENT_SIMULATED,
    STACK_KEY,
    STORAGE_KEY,
    FakeUser,
)
from maxo.dialogs.api.protocols import MessageManagerProtocol, MessageNotModified
from maxo.dialogs.context.media_storage import MediaIdStorage
from maxo.dialogs.context.storage import StorageProxy
from maxo.dialogs.manager.bg_manager import BgManager
from maxo.dialogs.manager.manager import ManagerImpl
from maxo.dialogs.manager.manager_middleware import MANAGER_KEY
from maxo.dialogs.setup import DialogRegistry
from maxo.dialogs.test_tools import MockMessageManager
from maxo.dialogs.test_tools.bot_client import FakeBot
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.kbd import Checkbox, ManagedCheckbox
from maxo.dialogs.widgets.media import StaticMedia
from maxo.dialogs.widgets.text import Const
from maxo.enums import AttachmentType, ChatType
from maxo.fsm import State, StatesGroup
from maxo.fsm.storages.memory import DisabledEventIsolation
from maxo.routing.events import ErrorEvent, MaxoUpdate
from maxo.routing.middlewares.update_context import UPDATE_CONTEXT_KEY, UpdateContext
from maxo.types import (
    Callback,
    CallbackButton,
    Message,
    MessageBody,
    MessageButton,
    MessageCallback,
    MessageCreated,
    Recipient,
)
from tests.constants import NOW
from tests.maxo_dialog.conftest import make_message_created, make_user

from .conftest import DialogEvents


class SG(StatesGroup):
    first = State()
    second = State()


class Other(StatesGroup):
    only = State()


def make_callback(with_message: bool = True) -> MessageCallback:
    kwargs: dict[str, Any] = {}
    if with_message:
        kwargs["message"] = Message(
            timestamp=NOW,
            recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=10, user_id=1),
            body=MessageBody(mid="m", seq=1),
        )
    return MessageCallback(
        timestamp=NOW,
        callback=Callback(
            callback_id="c",
            user=make_user(),
            timestamp=NOW,
            payload="p",
        ),
        **kwargs,
    )


def make_context(state: State = SG.first) -> Context:
    return Context(
        _intent_id="intent",
        _stack_id=DEFAULT_STACK_ID,
        state=state,
        start_data={"s": 1},
        widget_data={},
        dialog_data={"d": 1},
    )


def make_manager(
    *,
    event: Any = None,
    state: State | None = SG.first,
    stack: Stack | None = None,
    getter: Any = None,
    chat_type: ChatType = ChatType.DIALOG,
    messages: MessageManagerProtocol | None = None,
    dispatcher: Dispatcher | None = None,
    dialog: Dialog | None = None,
    launch_mode: LaunchMode = LaunchMode.STANDARD,
) -> ManagerImpl:
    stack = stack if stack is not None else Stack(_id=DEFAULT_STACK_ID)
    real_context = make_context(state) if state is not None else None
    bot = FakeBot()
    dp = dispatcher or Dispatcher()
    main = dialog or Dialog(
        Window(
            Const("first"),
            Checkbox(Const("on"), Const("off"), id="check"),
            state=SG.first,
        ),
        Window(Const("second"), state=SG.second),
        launch_mode=launch_mode,
    )
    dp.include(main, Dialog(Window(Const("other"), state=Other.only)))
    registry = DialogRegistry(dp)
    proxy = StorageProxy(
        storage=JsonMemoryStorage(),
        events_isolation=DisabledEventIsolation(),
        user_id=1,
        chat_id=10,
        chat_type=chat_type,
        bot=bot,
        state_groups=registry.states_groups(),
    )
    ctx = Ctx(
        {
            "bot": bot,
            STACK_KEY: stack,
            CONTEXT_KEY: real_context,
            STORAGE_KEY: proxy,
            UPDATE_CONTEXT_KEY: UpdateContext(chat_id=10, user_id=1, type=chat_type),
            EVENT_CONTEXT_KEY: EventContext(
                bot=bot,
                chat=None,
                chat_id=10,
                chat_type=chat_type,
                user=make_user(),
                user_id=1,
            ),
        },
    )
    manager = ManagerImpl(
        event=event if event is not None else make_message_created(),
        message_manager=messages or MockMessageManager(),
        media_id_storage=MediaIdStorage(),
        registry=registry,
        router=dp,
        ctx=ctx,
        getter=getter,
    )
    ctx[MANAGER_KEY] = manager
    return manager


@pytest.fixture
def messages() -> AsyncMock:
    outbox = AsyncMock(spec=MessageManagerProtocol)
    outbox.show_message.return_value = OldMessage(
        recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=10, user_id=1),
        message_id="55",
        sequence_id=55,
        text="sent",
        attachments=[],
    )
    return outbox


class TestContextAccess:
    def test_dialog_and_start_data(self) -> None:
        manager = make_manager()

        assert manager.dialog_data == {"d": 1}
        assert manager.start_data == {"s": 1}

    def test_check_disabled(self) -> None:
        manager = make_manager()
        manager.disabled = True

        with pytest.raises(IncorrectBackgroundError):
            manager.check_disabled()

    def test_current_context_without_context(self) -> None:
        manager = make_manager(state=None)

        with pytest.raises(NoContextError):
            manager.current_context()

    def test_has_context(self) -> None:
        assert make_manager().has_context() is True
        assert make_manager(state=None).has_context() is False

    def test_is_preview_is_false(self) -> None:
        assert make_manager().is_preview() is False

    def test_middleware_data_and_event(self) -> None:
        event = make_message_created()
        manager = make_manager(event=event)

        assert manager.middleware_data[UPDATE_CONTEXT_KEY] == UpdateContext(
            chat_id=10,
            user_id=1,
            type=ChatType.DIALOG,
        )
        assert manager.event is event

    async def test_load_data_without_getter(self) -> None:
        data = await make_manager().load_data()

        assert data["dialog_data"] == {"d": 1}
        assert data["start_data"] == {"s": 1}

    async def test_load_data_with_getter(self) -> None:
        getter = AsyncMock(return_value={"extra": 1})

        data = await make_manager(getter=getter).load_data()

        assert data["extra"] == 1

    async def test_close_manager_disables(self) -> None:
        manager = make_manager()

        await manager.close_manager()

        assert manager.disabled is True

    async def test_fg_returns_self(self) -> None:
        manager = make_manager()

        async with manager.fg() as fg:
            assert fg is manager


class TestNavigation:
    async def test_next(self) -> None:
        manager = make_manager()

        await manager.next()

        assert manager.current_context().state == SG.second

    async def test_next_beyond_last(self) -> None:
        manager = make_manager(state=SG.second)

        with pytest.raises(ValueError, match="non-existent state"):
            await manager.next()

    async def test_back(self) -> None:
        manager = make_manager(state=SG.second)

        await manager.back()

        assert manager.current_context().state == SG.first

    async def test_back_before_first(self) -> None:
        manager = make_manager()

        with pytest.raises(ValueError, match="non-existent state"):
            await manager.back()

    async def test_switch_to_other_group_rejected(self) -> None:
        manager = make_manager()

        with pytest.raises(ValueError, match="another state group"):
            await manager.switch_to(Other.only)

    async def test_switch_to_sets_state_and_show_mode(self) -> None:
        manager = make_manager()

        await manager.switch_to(SG.second, ShowMode.EDIT)

        assert manager.current_context().state == SG.second
        assert manager.show_mode is ShowMode.EDIT


class TestStartModes:
    async def test_unknown_start_mode(self) -> None:
        manager = make_manager()

        with pytest.raises(ValueError, match="Unknown start mode"):
            await manager.start(SG.first, mode="nope")  # type: ignore[arg-type]

    async def test_reset_stack_clears_contexts(self) -> None:
        stack = Stack(_id=DEFAULT_STACK_ID)
        stack.push(SG.first, {})
        manager = make_manager(stack=stack)

        await manager.reset_stack(remove_keyboard=False)

        assert stack.empty()
        assert not manager.has_context()

    @pytest.mark.parametrize(
        ("mode", "expected"),
        [
            (ShowMode.AUTO, ShowMode.SEND),
            (ShowMode.DELETE_AND_SEND, ShowMode.DELETE_AND_SEND),
        ],
    )
    async def test_reset_stack_removes_keyboard(
        self,
        messages: AsyncMock,
        mode: ShowMode,
        expected: ShowMode,
    ) -> None:
        stack = Stack(_id=DEFAULT_STACK_ID, last_message_id="1")
        manager = make_manager(stack=stack, messages=messages)
        manager.show_mode = mode

        await manager.reset_stack(remove_keyboard=True)

        messages.remove_kbd.assert_awaited_once()
        assert messages.remove_kbd.await_args.kwargs["show_mode"] is expected
        assert stack.last_message_id is None


class TestLaunchMode:
    @pytest.mark.parametrize(
        ("mode", "remaining"),
        [
            (LaunchMode.EXCLUSIVE, []),
            (LaunchMode.SINGLE_TOP, ["previous"]),
            (LaunchMode.STANDARD, ["previous", "intent"]),
        ],
    )
    async def test_start_updates_stack(
        self,
        mode: LaunchMode,
        remaining: list[str],
    ) -> None:
        stack = Stack(_id=DEFAULT_STACK_ID, intents=["previous", "intent"])
        state = Other.only if mode is LaunchMode.EXCLUSIVE else SG.first
        manager = make_manager(stack=stack, state=state, launch_mode=mode)

        await manager.start(SG.second, data={"new": 2})

        assert stack.intents == [*remaining, manager.current_context().id]
        assert manager.current_context().state == SG.second
        assert manager.start_data == {"new": 2}


class TestKeyboardCompatibility:
    @pytest.mark.parametrize(
        ("stack_id", "button"),
        [
            (DEFAULT_STACK_ID, MessageButton(text="b")),
            ("other", CallbackButton(text="b", payload="p")),
        ],
    )
    async def test_allowed_buttons(
        self,
        stack_id: str,
        button: MessageButton | CallbackButton,
        messages: AsyncMock,
    ) -> None:
        factory = MagicMock(render_markup=AsyncMock(return_value=[[button]]))
        dialog = Dialog(Window(Const("test"), state=SG.first, markup_factory=factory))
        manager = make_manager(
            stack=Stack(_id=stack_id),
            dialog=dialog,
            messages=messages,
        )

        await manager.show()

        assert messages.show_message.await_args.args[1].keyboard == [[button]]

    async def test_non_default_stack_rejects_message_button(self) -> None:
        factory = MagicMock(
            render_markup=AsyncMock(return_value=[[MessageButton(text="b")]]),
        )
        dialog = Dialog(Window(Const("test"), state=SG.first, markup_factory=factory))
        manager = make_manager(stack=Stack(_id="other"), dialog=dialog)

        with pytest.raises(InvalidKeyboardType):
            await manager.show()


class TestAnswerCallback:
    async def test_ignores_non_callback_event(
        self,
        message_manager: MockMessageManager,
    ) -> None:
        manager = make_manager(messages=message_manager)
        await manager.answer_callback()
        assert not message_manager.answered_callbacks

    async def test_ignores_simulated_event(
        self,
        message_manager: MockMessageManager,
    ) -> None:
        manager = make_manager(event=make_callback(), messages=message_manager)
        manager.middleware_data[EVENT_SIMULATED] = True

        await manager.answer_callback()

        assert not message_manager.answered_callbacks

    async def test_answers_real_callback(
        self,
        message_manager: MockMessageManager,
    ) -> None:
        manager = make_manager(event=make_callback(), messages=message_manager)
        await manager.answer_callback()
        message_manager.assert_answered("c")


class TestShow:
    async def test_no_update_skips_rendering(self, messages: AsyncMock) -> None:
        getter = AsyncMock()
        manager = make_manager(messages=messages, getter=getter)
        manager.show_mode = ShowMode.NO_UPDATE

        await manager.show()

        getter.assert_not_awaited()
        messages.show_message.assert_not_awaited()

    async def test_remove_kbd_skipped_without_last_message(
        self,
        messages: AsyncMock,
    ) -> None:
        manager = make_manager(messages=messages)

        await manager.reset_stack()

        messages.remove_kbd.assert_not_awaited()

    @pytest.mark.parametrize(
        ("mode", "chat_type", "stack_id", "callback", "expected"),
        [
            (
                ShowMode.DELETE_AND_SEND,
                ChatType.DIALOG,
                "",
                False,
                ShowMode.DELETE_AND_SEND,
            ),
            (ShowMode.AUTO, ChatType.CHAT, "", False, ShowMode.EDIT),
            (ShowMode.AUTO, ChatType.DIALOG, "other", False, ShowMode.EDIT),
            (ShowMode.AUTO, ChatType.DIALOG, "", False, ShowMode.SEND),
            (ShowMode.AUTO, ChatType.DIALOG, "", True, ShowMode.EDIT),
        ],
    )
    async def test_rendered_show_mode(
        self,
        messages: AsyncMock,
        mode: ShowMode,
        chat_type: ChatType,
        stack_id: str,
        callback: bool,
        expected: ShowMode,
    ) -> None:
        manager = make_manager(
            stack=Stack(_id=stack_id),
            event=make_callback() if callback else make_message_created(),
            chat_type=chat_type,
            messages=messages,
        )
        manager.show_mode = mode

        await manager.show()

        assert messages.show_message.await_args.args[1].show_mode is expected

    async def test_save_and_restore_last_message(self, messages: AsyncMock) -> None:
        manager = make_manager(messages=messages)

        await manager.show()
        await manager.show()

        old_message = messages.show_message.await_args.args[2]
        assert old_message.message_id == "55"
        assert old_message.sequence_id == 55


class TestBackground:
    def test_bg_keeps_current_stack_and_intent(self) -> None:
        manager = make_manager(stack=Stack(_id="other"))

        child = manager.bg()

        assert isinstance(child, BgManager)
        assert child.stack_id == "other"
        assert child.intent_id == "intent"

    def test_bg_for_other_chat_resets_stack(self) -> None:
        manager = make_manager(stack=Stack(_id="other"))

        child = manager.bg(chat_id=99)

        assert isinstance(child, BgManager)
        assert child.stack_id == DEFAULT_STACK_ID
        assert child.intent_id is None

    def test_bg_for_other_user_resets_stack(self) -> None:
        manager = make_manager(stack=Stack(_id="other"))

        child = manager.bg(user_id=2)

        assert isinstance(child, BgManager)
        assert child.stack_id == DEFAULT_STACK_ID
        assert child.intent_id is None

    async def test_bg_keeps_current_user(self, events: DialogEvents) -> None:
        manager = make_manager(
            event=make_callback(with_message=False),
            dispatcher=events.dispatcher,
        )
        event_context: EventContext = manager.middleware_data[EVENT_CONTEXT_KEY]

        await manager.bg().update()

        assert (await events.receive()).user is event_context.user

    async def test_bg_for_event_without_user(self, events: DialogEvents) -> None:
        channel_post = MessageCreated(
            timestamp=NOW,
            message=Message(
                timestamp=NOW,
                recipient=Recipient(chat_type=ChatType.CHANNEL, chat_id=10),
                body=MessageBody(mid="m", seq=1, text="post"),
            ),
        )
        manager = make_manager(
            event=channel_post,
            chat_type=ChatType.CHANNEL,
            dispatcher=events.dispatcher,
        )
        event_context: EventContext = manager.middleware_data[EVENT_CONTEXT_KEY]
        event_context.user = None
        event_context.user_id = None

        await manager.bg(user_id=42).update()

        user = (await events.receive()).user
        assert isinstance(user, FakeUser)
        assert user.id == 42

    def test_bg_requires_chat_id_without_update_context(self) -> None:
        manager = make_manager()
        del manager.middleware_data[UPDATE_CONTEXT_KEY]

        with pytest.raises(ValueError, match="Explicit `chat_id` is required"):
            manager.bg()

    async def test_bg_for_explicit_id(self, events: DialogEvents) -> None:
        manager = make_manager(dispatcher=events.dispatcher)

        await manager.bg(chat_id=99).update()

        assert (await events.receive()).recipient.chat_id == 99


class TestUpdate:
    async def test_update_merges_dialog_data(
        self,
        message_manager: MockMessageManager,
    ) -> None:
        manager = make_manager(messages=message_manager)

        await manager.update({"new": 2})

        assert manager.dialog_data == {"d": 1, "new": 2}
        assert message_manager.one_message().body.text == "first"

    async def test_update_without_data(
        self,
        message_manager: MockMessageManager,
    ) -> None:
        manager = make_manager(messages=message_manager)

        await manager.update()

        assert manager.dialog_data == {"d": 1}
        assert message_manager.one_message().body.text == "first"


class TestFind:
    def test_find_missing_widget(self) -> None:
        assert make_manager().find("nope") is None

    async def test_find_returns_managed_widget(self) -> None:
        manager = make_manager()
        widget = manager.find("check")
        assert isinstance(widget, ManagedCheckbox)

        await widget.set_checked(True)

        assert manager.current_context().widget_data["check"] is True


class TestStartNewStack:
    async def test_new_stack_sends_background_start(self, events: DialogEvents) -> None:
        manager = make_manager(dispatcher=events.dispatcher)

        await manager.start(SG.first, mode=StartMode.NEW_STACK)

        event = await events.receive()
        assert isinstance(event, DialogStartEvent)
        assert event.stack_id
        assert event.stack_id != manager.current_stack().id
        assert event.new_state == SG.first
        assert event.mode is StartMode.NORMAL

    async def test_reset_stack_mode(self, message_manager: MockMessageManager) -> None:
        stack = Stack(_id=DEFAULT_STACK_ID, intents=["previous", "intent"])
        manager = make_manager(stack=stack, messages=message_manager)

        await manager.start(SG.second, mode=StartMode.RESET_STACK)

        assert stack.intents == [manager.current_context().id]
        assert manager.current_context().state == SG.second
        assert message_manager.one_message().body.text == "second"


class TestStartNormal:
    async def test_rejects_start_on_top_of_exclusive(self) -> None:
        stack = Stack(_id=DEFAULT_STACK_ID, intents=["intent"])
        manager = make_manager(stack=stack, launch_mode=LaunchMode.EXCLUSIVE)

        with pytest.raises(ValueError, match="launch_mode"):
            await manager.start(SG.first)


class TestShowErrors:
    async def test_message_not_modified_skips_saving(self, messages: AsyncMock) -> None:
        stack = Stack(_id=DEFAULT_STACK_ID, last_message_id="old", last_sequence_id=33)
        manager = make_manager(messages=messages, stack=stack)
        messages.show_message.side_effect = MessageNotModified

        await manager.show()

        messages.show_message.assert_awaited_once()
        assert stack.last_message_id == "old"
        assert stack.last_sequence_id == 33

    async def test_render_error_gets_state_note(self) -> None:
        manager = make_manager(getter=AsyncMock(side_effect=RuntimeError("boom")))

        with pytest.raises(RuntimeError, match="boom") as info:
            await manager.show()

        assert any("maxo.dialogs state" in note for note in info.value.__notes__)


class TestLoadCachedMedia:
    @pytest.mark.parametrize("explicit", [True, False])
    async def test_loads_media_id_only_when_missing(
        self,
        explicit: bool,
        messages: AsyncMock,
    ) -> None:
        url = "https://example.test/a.png"
        supplied = MediaId(token="explicit")  # noqa: S106
        cached = MediaId(token="cached")  # noqa: S106
        media = StaticMedia(
            url=url,
            media_params={"media_id": supplied} if explicit else {},
        )
        manager = make_manager(
            dialog=Dialog(Window(Const("test"), media, state=SG.first)),
            messages=messages,
        )
        await manager.media_id_storage.save_media_id(
            None,
            url,
            AttachmentType.IMAGE,
            cached,
        )

        await manager.show()

        (attachment,) = messages.show_message.await_args.args[1].media
        assert attachment.media_id == (supplied if explicit else cached)


class TestGetLastMessage:
    async def test_restores_from_stack_for_callback(self, messages: AsyncMock) -> None:
        stack = Stack(_id=DEFAULT_STACK_ID, last_message_id="55", last_sequence_id=55)
        manager = make_manager(
            stack=stack,
            event=make_callback(with_message=False),
            messages=messages,
        )

        await manager.show()

        old_message = messages.show_message.await_args.args[2]
        assert old_message.message_id == "55"

    async def test_returns_none_without_last_message(self, messages: AsyncMock) -> None:
        manager = make_manager(
            event=make_callback(with_message=False),
            messages=messages,
        )

        await manager.show()

        assert messages.show_message.await_args.args[2] is None

    async def test_unwraps_error_event(self, messages: AsyncMock) -> None:
        error_event = ErrorEvent(
            exception=RuntimeError("x"),
            update=MaxoUpdate(update=make_callback()),
        )
        manager = make_manager(event=error_event, messages=messages)

        await manager.show()

        assert messages.show_message.await_args.args[2].message_id == "m"


class TestClosedManager:
    @pytest.mark.parametrize(
        "call",
        [
            pytest.param(lambda m: m.next(), id="next"),
            pytest.param(lambda m: m.back(), id="back"),
            pytest.param(lambda m: m.update(), id="update"),
            pytest.param(lambda m: m.show(), id="show"),
            pytest.param(lambda m: m.answer_callback(), id="answer_callback"),
        ],
    )
    async def test_raises_background_error(
        self,
        call: Callable[[ManagerImpl], Awaitable[None]],
    ) -> None:
        manager = make_manager(event=make_callback())
        await manager.close_manager()

        with pytest.raises(IncorrectBackgroundError) as info:
            await call(manager)

        assert info.value.__context__ is None
