from collections.abc import MutableMapping, MutableSequence
from functools import partial
from typing import Any

from maxo.errors.routing import RouterAlreadyIncludedError
from maxo.routing.ctx import Ctx
from maxo.routing.events import ErrorEvent
from maxo.routing.interfaces import BaseRouter, NextMiddleware, Observer
from maxo.routing.interfaces.router import RouterState
from maxo.routing.middlewares.state import (
    EmptyMiddlewareManagerState,
    StartedMiddlewareManagerState,
)
from maxo.routing.observers import SignalObserver, UpdateObserver
from maxo.routing.observers.state import EmptyObserverState, StartedObserverState
from maxo.routing.routers.state import EmptyRouterState, StartedRouterState
from maxo.routing.sentinels import UNHANDLED
from maxo.routing.signals.shutdown import AfterShutdown, BeforeShutdown
from maxo.routing.signals.startup import AfterStartup, BeforeStartup
from maxo.routing.utils.get_default_name import get_router_default_name
from maxo.types import (
    BotAddedToChat,
    BotAdminPermissionsChanged,
    BotRemovedFromChat,
    BotStarted,
    BotStopped,
    ChatTitleChanged,
    CommentCreated,
    CommentEdited,
    CommentRemoved,
    DialogCleared,
    DialogMuted,
    DialogRemoved,
    DialogUnmuted,
    MessageCallback,
    MessageCreated,
    MessageEdited,
    MessageRemoved,
    UserAddedToChat,
    UserRemovedFromChat,
)
from maxo.types.base import BaseUpdate


class Router(BaseRouter):
    def __init__(self, name: str | None = None) -> None:
        self.bot_added_to_chat = UpdateObserver[BotAddedToChat]()
        self.bot_admin_permissions_changed = UpdateObserver[
            BotAdminPermissionsChanged
        ]()
        self.bot_removed_from_chat = UpdateObserver[BotRemovedFromChat]()
        self.bot_started = UpdateObserver[BotStarted]()
        self.bot_stopped = UpdateObserver[BotStopped]()
        self.chat_title_changed = UpdateObserver[ChatTitleChanged]()
        self.comment_created = UpdateObserver[CommentCreated]()
        self.comment_edited = UpdateObserver[CommentEdited]()
        self.comment_removed = UpdateObserver[CommentRemoved]()
        self.dialog_cleared = UpdateObserver[DialogCleared]()
        self.dialog_muted = UpdateObserver[DialogMuted]()
        self.dialog_removed = UpdateObserver[DialogRemoved]()
        self.dialog_unmuted = UpdateObserver[DialogUnmuted]()
        self.message_callback = UpdateObserver[MessageCallback]()
        self.message_created = UpdateObserver[MessageCreated]()
        self.message_edited = UpdateObserver[MessageEdited]()
        self.message_removed = UpdateObserver[MessageRemoved]()
        self.user_added_to_chat = UpdateObserver[UserAddedToChat]()
        self.user_removed_from_chat = UpdateObserver[UserRemovedFromChat]()

        self.message = self.message_created  # Подражание aiogram
        self.callback_query = self.message_callback  # Подражание aiogram
        self.edited_message = self.message_edited  # Подражание aiogram

        self.exception = self.exceptions = self.error = self.errors = UpdateObserver[
            ErrorEvent[Any, Any]
        ]()

        self.before_startup = SignalObserver[BeforeStartup]()
        self.after_startup = SignalObserver[AfterStartup]()
        self.before_shutdown = SignalObserver[BeforeShutdown]()
        self.after_shutdown = SignalObserver[AfterShutdown]()

        self._observers: dict[Any, Observer[Any, Any, Any]] = {
            BotAddedToChat: self.bot_added_to_chat,
            BotAdminPermissionsChanged: self.bot_admin_permissions_changed,
            BotRemovedFromChat: self.bot_removed_from_chat,
            BotStarted: self.bot_started,
            BotStopped: self.bot_stopped,
            ChatTitleChanged: self.chat_title_changed,
            CommentCreated: self.comment_created,
            CommentEdited: self.comment_edited,
            CommentRemoved: self.comment_removed,
            DialogCleared: self.dialog_cleared,
            DialogMuted: self.dialog_muted,
            DialogRemoved: self.dialog_removed,
            DialogUnmuted: self.dialog_unmuted,
            MessageCallback: self.message_callback,
            MessageCreated: self.message_created,
            MessageEdited: self.message_edited,
            MessageRemoved: self.message_removed,
            UserAddedToChat: self.user_added_to_chat,
            UserRemovedFromChat: self.user_removed_from_chat,
            ErrorEvent: self.exception,
            BeforeStartup: self.before_startup,
            AfterStartup: self.after_startup,
            BeforeShutdown: self.before_shutdown,
            AfterShutdown: self.after_shutdown,
        }

        if name is None:
            name = get_router_default_name()

        self._name = name
        self._children_routers: MutableSequence[BaseRouter] = []
        self._parent_router: BaseRouter | None = None
        self._state: RouterState = EmptyRouterState()
        self._started_observers: tuple[Observer[Any, Any, Any], ...] = ()
        self._outer_chains: dict[int, NextMiddleware[BaseUpdate]] = {}

    def __repr__(self) -> str:
        return f"<Router {self._name!r}>"

    @property
    def state(self) -> RouterState:
        return self._state

    @state.setter
    def state(self, value: RouterState) -> None:
        self._state = value
        self._outer_chains.clear()
        if isinstance(value, StartedRouterState):
            observers = {
                id(obs): obs
                for obs in (*self._started_observers, *self.observers.values())
            }
            self._started_observers = tuple(observers.values())
            for observer in self._started_observers:
                outer = observer.middleware.outer
                if outer.middlewares:
                    self._outer_chains[id(observer)] = outer.wrap_middlewares(
                        partial(self._trigger, observer=observer),
                    )

    @property
    def name(self) -> str:
        return self._name

    @property
    def observers(self) -> MutableMapping[Any, Observer[Any, Any, Any]]:
        return self._observers

    @property
    def children_routers(self) -> MutableSequence[BaseRouter]:
        return self._children_routers

    def include(self, *routers: BaseRouter) -> None:
        self.state.ensure_include()
        for router in routers:
            if router.parent_router is not None:
                raise RouterAlreadyIncludedError(router, router.parent_router)
            router.parent_router = self
            self.children_routers.append(router)

    async def trigger_child(self, ctx: Ctx) -> Any:
        for child_router in self.children_routers:
            result = await child_router.trigger(ctx)
            if result is UNHANDLED:
                continue
            return result
        return UNHANDLED

    async def trigger(self, ctx: Ctx) -> Any:
        update_type = type(ctx["update"])
        if issubclass(update_type, BeforeStartup):
            self._set_started(started=True)
        elif issubclass(update_type, BeforeShutdown):
            self._set_started(started=False)

        observer = self.observers.get(update_type)
        if observer is None:
            return await self.trigger_child(ctx)

        outer = observer.middleware.outer
        if not outer.middlewares:
            return await self._trigger(ctx, observer=observer)

        chain = self._outer_chains.get(id(observer))
        if chain is None:
            chain = outer.wrap_middlewares(partial(self._trigger, observer=observer))
        return await chain(ctx)

    async def _trigger(self, ctx: Ctx, *, observer: Observer[Any, Any, Any]) -> Any:
        if not await observer.execute_filter(ctx):
            return UNHANDLED

        result = await observer.handler_lookup(ctx)
        if result is UNHANDLED:
            return await self.trigger_child(ctx)
        return result

    def _set_started(self, *, started: bool) -> None:
        router_state = StartedRouterState if started else EmptyRouterState
        nested = self.parent_router is not None
        observer_state = StartedObserverState if started else EmptyObserverState
        middleware_state = (
            StartedMiddlewareManagerState if started else EmptyMiddlewareManagerState
        )
        seen: set[int] = set()
        pending: list[BaseRouter] = [self]
        while pending:
            router = pending.pop()
            if id(router) in seen:
                continue
            seen.add(id(router))
            pending.extend(router.children_routers)
            if nested and isinstance(router.state, router_state):
                continue
            router.state = router_state()
            observers = (
                Router._active_observers(router) if isinstance(router, Router) else ()
            )
            for observer in observers or router.observers.values():
                observer.state = observer_state()
                observer.middleware.inner.state = middleware_state()
                observer.middleware.outer.state = middleware_state()

    @property
    def parent_router(self) -> BaseRouter | None:
        return self._parent_router

    @parent_router.setter
    def parent_router(self, value: BaseRouter | None) -> None:
        self._parent_router = value

    def _active_observers(self) -> tuple[Observer[Any, Any, Any], ...]:
        observers = self._started_observers
        if isinstance(self.state, EmptyRouterState):
            self._started_observers = ()
        return observers
