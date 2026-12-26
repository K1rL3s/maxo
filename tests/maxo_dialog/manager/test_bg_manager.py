import asyncio
from collections.abc import Awaitable, Callable
from unittest.mock import AsyncMock, MagicMock

import pytest

from maxo import Bot, Dispatcher
from maxo.dialogs.api.entities import (
    DEFAULT_STACK_ID,
    DialogAction,
    DialogStartEvent,
    DialogSwitchEvent,
    ShowMode,
    StartMode,
)
from maxo.dialogs.api.entities.update_event import DialogFgEvent
from maxo.dialogs.api.exceptions import DialogsError
from maxo.dialogs.api.internal import FakeUser
from maxo.dialogs.manager.bg_manager import BgManager, BgManagerFactoryImpl
from maxo.dialogs.test_tools.bot_client import FakeBot
from maxo.enums import ChatType
from maxo.fsm import State, StatesGroup
from maxo.routing.observers import UpdateObserver
from maxo.types import User
from tests.conftest import only_request, response
from tests.constants import NOW

from .conftest import DialogEvents


class SG(StatesGroup):
    first = State()


def real_user(user_id: int = 7) -> User:
    return User(
        user_id=user_id,
        is_bot=False,
        first_name="Real",
        last_activity_time=NOW,
    )


def fake_user(user_id: int = 7) -> FakeUser:
    return FakeUser(
        user_id=user_id,
        is_bot=False,
        first_name="",
        last_activity_time=NOW,
    )


def make_manager(
    dp: Dispatcher,
    *,
    user: User | None = None,
    chat_id: int | None = 1,
    chat_type: ChatType = ChatType.CHAT,
    load: bool = False,
    bot: Bot | None = None,
) -> BgManager:
    return BgManager(
        user=user or fake_user(),
        chat_id=chat_id,
        bot=bot or FakeBot(),
        dp=dp,
        intent_id="intent",
        stack_id="stack",
        load=load,
        chat_type=chat_type,
    )


class TestBg:
    @pytest.mark.parametrize("user_id", [None, 7])
    async def test_keeps_stack_and_intent_for_same_context(
        self,
        events: DialogEvents,
        user_id: int | None,
    ) -> None:
        user = real_user()
        child = make_manager(events.dispatcher, user=user).bg(user_id=user_id)

        await child.update()

        event = await events.receive()
        assert event.stack_id == "stack"
        assert event.intent_id == "intent"
        assert event.recipient.chat_id == 1
        assert event.user is user

    async def test_resets_stack_for_other_context(self, events: DialogEvents) -> None:
        child = make_manager(events.dispatcher).bg(user_id=99, chat_id=2)

        await child.update()

        event = await events.receive()
        assert event.stack_id == DEFAULT_STACK_ID
        assert event.intent_id is None
        assert event.recipient.chat_id == 2
        assert isinstance(event.user, FakeUser)
        assert event.user.id == 99

    async def test_explicit_stack_id_drops_intent(self, events: DialogEvents) -> None:
        child = make_manager(events.dispatcher).bg(stack_id="other")

        await child.update()

        event = await events.receive()
        assert event.stack_id == "other"
        assert event.intent_id is None


class TestLoad:
    @pytest.mark.parametrize(
        ("load", "user", "chat_id"),
        [(False, fake_user(), 1), (True, real_user(), 1), (True, fake_user(), None)],
    )
    async def test_skips_unnecessary_lookup(
        self,
        api_bot: Bot,
        make_request: AsyncMock,
        events: DialogEvents,
        load: bool,
        user: User,
        chat_id: int | None,
    ) -> None:
        manager = make_manager(
            events.dispatcher,
            bot=api_bot,
            load=load,
            user=user,
            chat_id=chat_id,
        )

        await manager.update()

        assert (await events.receive()).user is user
        make_request.assert_not_awaited()

    async def test_loads_user_from_dialog(
        self,
        api_bot: Bot,
        make_request: AsyncMock,
        events: DialogEvents,
    ) -> None:
        make_request.return_value = response(
            {
                "chat_id": 1,
                "type": "dialog",
                "status": "active",
                "last_event_time": 1000,
                "participants_count": 2,
                "is_public": False,
                "dialog_with_user": {
                    "user_id": 7,
                    "first_name": "Real",
                    "is_bot": False,
                },
            },
        )
        manager = make_manager(
            events.dispatcher,
            bot=api_bot,
            load=True,
            chat_type=ChatType.DIALOG,
        )

        await manager.update()

        assert only_request(make_request).url == "chats/1"
        event = await events.receive()
        assert event.user is not None
        assert event.user.first_name == "Real"

    @pytest.mark.parametrize("found", [True, False])
    async def test_loads_user_from_chat_members(
        self,
        api_bot: Bot,
        make_request: AsyncMock,
        events: DialogEvents,
        found: bool,
    ) -> None:
        member = {
            "user_id": 7,
            "first_name": "Real",
            "is_bot": False,
            "is_admin": False,
            "is_owner": False,
            "join_time": 0,
            "last_access_time": 0,
        }
        make_request.return_value = response({"members": [member] if found else []})
        manager = make_manager(events.dispatcher, bot=api_bot, load=True)

        await manager.update()

        request = only_request(make_request)
        assert request.url == "chats/1/members"
        assert request.query == {"user_ids": "7"}
        user = (await events.receive()).user
        if found:
            assert user is not None
            assert user.first_name == "Real"
        else:
            assert isinstance(user, FakeUser)


class TestNotifications:
    async def test_done(self, events: DialogEvents) -> None:
        manager = make_manager(events.dispatcher)

        await manager.done(result={"a": 1}, show_mode=ShowMode.EDIT)

        event = await events.receive()
        assert event.action is DialogAction.DONE
        assert event.data == {"a": 1}
        assert event.show_mode is ShowMode.EDIT

    async def test_start(self, events: DialogEvents) -> None:
        manager = make_manager(events.dispatcher)

        await manager.start(SG.first, data={"x": 1}, mode=StartMode.RESET_STACK)

        event = await events.receive()
        assert isinstance(event, DialogStartEvent)
        assert event.new_state == SG.first
        assert event.data == {"x": 1}
        assert event.mode is StartMode.RESET_STACK

    async def test_switch_to(self, events: DialogEvents) -> None:
        manager = make_manager(events.dispatcher)

        await manager.switch_to(SG.first)

        event = await events.receive()
        assert isinstance(event, DialogSwitchEvent)
        assert event.new_state == SG.first

    @pytest.mark.parametrize("data", [None, {"k": "v"}])
    async def test_update(
        self,
        events: DialogEvents,
        data: dict[str, str] | None,
    ) -> None:
        manager = make_manager(events.dispatcher)

        await manager.update(data)

        event = await events.receive()
        assert event.action is DialogAction.UPDATE
        assert event.data == (data or {})


class TestForeground:
    async def test_fg_yields_manager_and_completes(self) -> None:
        inner = MagicMock()
        finished = asyncio.Event()

        async def process(update: DialogFgEvent) -> None:
            update.entered.set_result(inner)
            await update.exited
            finished.set()

        manager = foreground_manager(process)
        async with asyncio.timeout(1), manager.fg() as fg_manager:
            assert fg_manager is inner
            assert not finished.is_set()
        assert finished.is_set()

    async def test_fg_propagates_exception(self) -> None:
        errors: list[RuntimeError] = []

        async def process(update: DialogFgEvent) -> None:
            update.entered.set_result(MagicMock())
            try:
                await update.exited
            except RuntimeError as error:
                errors.append(error)

        manager = foreground_manager(process)
        with pytest.raises(RuntimeError, match="boom") as caught:
            async with asyncio.timeout(1), manager.fg():
                raise RuntimeError("boom")
        assert errors == [caught.value]

    async def test_fg_raises_error_of_failed_event(self) -> None:
        async def process(update: DialogFgEvent) -> None:
            raise RuntimeError("boom")

        with pytest.raises(RuntimeError, match="boom"):
            await asyncio.wait_for(enter_fg(foreground_manager(process)), timeout=1)

    async def test_fg_raises_when_event_is_not_handled(self) -> None:
        async def process(update: DialogFgEvent) -> None:
            pass

        with pytest.raises(DialogsError):
            await asyncio.wait_for(enter_fg(foreground_manager(process)), timeout=1)

    async def test_fg_cancelled_before_enter_does_not_wait_event(self) -> None:
        started = asyncio.Event()
        release = asyncio.Event()
        finished = asyncio.Event()

        async def process(update: DialogFgEvent) -> None:
            started.set()
            await release.wait()
            finished.set()

        task = asyncio.create_task(enter_fg(foreground_manager(process)))
        try:
            await asyncio.wait_for(started.wait(), timeout=1)
            task.cancel()
            await wait_done(task)
            assert task.cancelled()
        finally:
            release.set()
        await asyncio.wait_for(finished.wait(), timeout=1)

    async def test_fg_cancelled_inside_body_releases_event(self) -> None:
        events: list[DialogFgEvent] = []
        inside = asyncio.Event()

        async def process(update: DialogFgEvent) -> None:
            events.append(update)
            update.entered.set_result(MagicMock())
            await update.exited

        async def use_fg() -> None:
            async with foreground_manager(process).fg():
                inside.set()
                await asyncio.Event().wait()

        task = asyncio.create_task(use_fg())
        await asyncio.wait_for(inside.wait(), timeout=1)
        task.cancel()
        await wait_done(task)

        assert task.cancelled()
        assert events[0].exited.cancelled()


class TestFactory:
    @pytest.mark.parametrize("stack_id", [None, "s"])
    async def test_builds_bg_manager(
        self,
        events: DialogEvents,
        stack_id: str | None,
    ) -> None:
        manager = BgManagerFactoryImpl(events.dispatcher).bg(
            bot=FakeBot(),
            user_id=5,
            chat_id=6,
            chat_type=ChatType.DIALOG,
            stack_id=stack_id,
        )

        await manager.update()

        event = await events.receive()
        assert event.stack_id == (stack_id or DEFAULT_STACK_ID)
        assert event.recipient.chat_id == 6
        assert event.recipient.user_id == 5
        assert event.recipient.chat_type is ChatType.DIALOG


def foreground_manager(
    process: Callable[[DialogFgEvent], Awaitable[None]],
) -> BgManager:
    dp = Dispatcher(disable_fsm=True)
    observer = UpdateObserver[DialogFgEvent]()

    async def on_fg(update: DialogFgEvent) -> None:
        await process(update)

    observer.handler(on_fg)
    dp.observers[DialogFgEvent] = observer
    return make_manager(dp)


async def enter_fg(manager: BgManager) -> None:
    async with manager.fg():
        pass


async def wait_done(task: asyncio.Task[None]) -> None:
    await asyncio.wait([task], timeout=1)
    assert task.done(), "fg() завис"


@pytest.mark.parametrize("child", [False, True])
async def test_bg_keeps_dialog_chat_type(events: DialogEvents, child: bool) -> None:
    manager = make_manager(events.dispatcher, chat_type=ChatType.DIALOG)
    if child:
        await manager.bg(user_id=99, chat_id=2).update()
    else:
        await manager.update()

    event = await events.receive()
    assert event.recipient.chat_type is ChatType.DIALOG
    assert event.recipient.chat_id == (2 if child else 1)


@pytest.mark.parametrize("use_factory", [False, True])
async def test_background_chat_type_defaults_to_chat(
    events: DialogEvents,
    use_factory: bool,
) -> None:
    if use_factory:
        factory = BgManagerFactoryImpl(events.dispatcher)
        await factory.bg(FakeBot(), user_id=7, chat_id=1).update()
    else:
        manager = BgManager(
            user=real_user(),
            chat_id=1,
            bot=FakeBot(),
            dp=events.dispatcher,
            intent_id=None,
            stack_id=None,
        )
        await manager.update()

    assert (await events.receive()).recipient.chat_type is ChatType.CHAT
