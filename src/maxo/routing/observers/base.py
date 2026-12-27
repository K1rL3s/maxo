from abc import ABC
from collections.abc import (
    Callable,
    Coroutine,
    Iterator,
    Mapping,
    MutableSequence,
    Sequence,
)
from contextlib import contextmanager
from typing import Any, TypeVar, cast

from maxo.routing.ctx import Ctx
from maxo.routing.filters.logic import combine_filters
from maxo.routing.flags import HANDLER_KEY
from maxo.routing.interfaces import Filter, Handler, NextMiddleware, Observer
from maxo.routing.interfaces.observer import ObserverState
from maxo.routing.middlewares.manager import MiddlewareManager, MiddlewareManagerFacade
from maxo.routing.observers.state import EmptyObserverState, StartedObserverState
from maxo.routing.sentinels import UNHANDLED, SkipHandler
from maxo.types.base import BaseUpdate

_UpdateT = TypeVar("_UpdateT", bound=BaseUpdate)
_ReturnT_co = TypeVar("_ReturnT_co", covariant=True)

_HandlerT = TypeVar("_HandlerT", bound=Handler[Any, Any])
_HandlerFnT = TypeVar("_HandlerFnT", bound=Callable[..., Coroutine[Any, Any, Any]])


class BaseObserver(Observer[_UpdateT, _HandlerT, _HandlerFnT], ABC):
    _filter: Filter[_UpdateT]
    _handlers: MutableSequence[_HandlerT]
    _middleware: MiddlewareManagerFacade[_UpdateT]
    _state: ObserverState

    __slots__ = (
        "_filter",
        "_handlers",
        "_inner_chains",
        "_middleware",
        "_state",
    )

    def __init__(self) -> None:
        self._handlers = []
        self._filter = combine_filters()
        self._middleware = MiddlewareManagerFacade()
        self._state = EmptyObserverState()
        self._inner_chains: dict[int, NextMiddleware[_UpdateT]] | None = None

    @property
    def state(self) -> ObserverState:
        return self._state

    @state.setter
    def state(self, value: ObserverState) -> None:
        self._state = value
        inner = self.middleware.inner
        if (
            self._handlers
            and inner.middlewares
            and isinstance(value, StartedObserverState)
        ):
            self._inner_chains = {
                id(handler): inner.wrap_middlewares(handler)
                for handler in self._handlers
            }
        else:
            self._inner_chains = None

    @property
    def handlers(self) -> Sequence[_HandlerT]:
        return self._handlers

    @property
    def middleware(self) -> MiddlewareManagerFacade[_UpdateT]:
        return self._middleware

    # Подражание aiogram,
    # чтобы по `router.message_created.outer_middleware(MyMiddleware())`
    # он добавлялся в outer-мидлвари
    @property
    def outer_middleware(self) -> MiddlewareManager[_UpdateT]:
        return self.middleware.outer

    def __call__(
        self,
        *filters: Filter[_UpdateT],
        flags: Mapping[str, Any] | None = None,
    ) -> Callable[[_HandlerFnT], _HandlerFnT]:
        def wrapper(handler_fn: _HandlerFnT) -> _HandlerFnT:
            return self.handler(handler_fn, *filters, flags=flags)

        return wrapper

    def filter(self, *filters: Filter[_UpdateT]) -> None:
        self._state.ensure_add_filter()

        self._filter = combine_filters(*filters)

    async def execute_filter(self, ctx: Ctx) -> bool:
        return await self._filter(ctx["update"], ctx)

    async def handler_lookup(self, ctx: Ctx) -> Any:
        for handler in self._handlers:
            with bind_handler(ctx, handler):
                if await handler.execute_filter(ctx):
                    try:
                        return await self.execute_handler(ctx, handler)
                    except SkipHandler:
                        continue

        return UNHANDLED

    async def execute_handler(
        self,
        ctx: Ctx,
        handler: _HandlerT,
    ) -> _ReturnT_co:
        chain = self._inner_chains.get(id(handler)) if self._inner_chains else None
        if chain is None:
            inner = self.middleware.inner
            chain = inner.wrap_middlewares(handler) if inner.middlewares else handler
        return cast(_ReturnT_co, await chain(ctx))


@contextmanager
def bind_handler(ctx: Ctx, handler: Handler[Any, Any]) -> Iterator[None]:
    had_handler = HANDLER_KEY in ctx
    previous_handler = ctx.get(HANDLER_KEY)

    ctx[HANDLER_KEY] = handler
    try:
        yield
    finally:
        if had_handler:
            ctx[HANDLER_KEY] = previous_handler
        else:
            ctx.pop(HANDLER_KEY, None)
