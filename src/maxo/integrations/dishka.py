# ruff: noqa: SLF001

__all__ = (
    "CONTAINER_NAME",
    "MaxoProvider",
    "inject",
    "setup_dishka",
)

from collections.abc import Callable
from inspect import Parameter, signature
from typing import Any, Concatenate, ParamSpec, TypeVar, overload

from dishka import AsyncContainer

from maxo.routing.events import MaxoUpdate
from maxo.routing.handlers.signal import SignalHandler, SignalHandlerFn
from maxo.routing.handlers.update import UpdateHandler, UpdateHandlerFn
from maxo.routing.interfaces import BaseRouter
from maxo.routing.interfaces.middleware import BaseMiddleware, NextMiddleware
from maxo.routing.observers import SignalObserver, UpdateObserver
from maxo.routing.signals import BaseSignal, BeforeStartup

try:
    from dishka import Provider, Scope, from_context
    from dishka.integrations.base import is_dishka_injected, wrap_injection
except ImportError as e:
    e.add_note(" * Please run `pip install maxo[dishka]`")
    raise

from maxo.bot.bot import Bot
from maxo.fsm.context import FSMContext
from maxo.fsm.storages.base import BaseStorage, RawState
from maxo.routing.ctx import Ctx
from maxo.routing.dispatcher import Dispatcher
from maxo.routing.middlewares.update_context import UpdateContext
from maxo.types.base import BaseUpdate

CONTAINER_NAME = "dishka_container"

_ReturnT = TypeVar("_ReturnT")
_ParamsP = ParamSpec("_ParamsP")
_UpdateT = TypeVar("_UpdateT", bound=BaseUpdate)
_SignalT = TypeVar("_SignalT", bound=BaseSignal)
_Handler = TypeVar("_Handler", bound=UpdateHandler[Any, Any] | SignalHandler[Any, Any])


_SignalHandlerFn = Callable[_ParamsP, _ReturnT]
_UpdateHandlerFn = Callable[Concatenate[_UpdateT, _ParamsP], _ReturnT]


@overload
def inject(
    func: _UpdateHandlerFn[_UpdateT, _ParamsP, _ReturnT],
) -> UpdateHandlerFn[_UpdateT, _ReturnT]: ...


@overload
def inject(
    func: _SignalHandlerFn[_ParamsP, _ReturnT],
) -> SignalHandlerFn[_SignalT, _ReturnT]: ...


def inject(func: Any) -> Any:
    if CONTAINER_NAME in signature(func).parameters:
        additional_params = []
    else:
        additional_params = [
            Parameter(
                name=CONTAINER_NAME,
                annotation=AsyncContainer,
                kind=Parameter.KEYWORD_ONLY,
            ),
        ]

    return wrap_injection(
        func=func,
        is_async=True,
        additional_params=additional_params,
        container_getter=lambda _, kwargs: kwargs[CONTAINER_NAME],
    )


def setup_dishka(
    container: AsyncContainer,
    dispatcher: Dispatcher,
    auto_inject: bool,
    extra_context: dict[Any, Any] | None = None,
) -> None:
    dispatcher.update.middleware.outer(
        DishkaMiddleware(container, extra_context),
    )
    dispatcher.workflow_data[CONTAINER_NAME] = container

    if auto_inject:

        async def _auto_inject(
            update: BeforeStartup,
            ctx: Ctx,
            next: NextMiddleware[BeforeStartup],
        ) -> object:
            inject_router(dispatcher)
            return await next(ctx)

        outer = dispatcher.before_startup.middleware.outer
        outer.state.ensure_add_middleware()
        outer.middlewares.insert(0, _auto_inject)


def inject_router(router: BaseRouter) -> None:
    seen: set[int] = set()
    pending = [router]
    while pending:
        sub_router = pending.pop()
        if id(sub_router) in seen:
            continue
        seen.add(id(sub_router))
        pending.extend(reversed(sub_router.children_routers))

        for observer in sub_router.observers.values():
            if not isinstance(observer, (UpdateObserver, SignalObserver)):
                continue

            for handler in observer.handlers:
                if not is_dishka_injected(handler._handler_fn):
                    inject_handler(handler)


def inject_handler(handler: _Handler) -> _Handler:
    wrapped = inject(handler._handler_fn)
    if wrapped is handler._handler_fn:
        return handler
    temp_handler = type(handler)(wrapped, flags=handler.flags)

    handler._handler_fn = temp_handler._handler_fn
    handler._flags = temp_handler._flags
    handler._awaitable = temp_handler._awaitable
    handler._params = temp_handler._params
    handler._varkw = temp_handler._varkw

    return handler


class DishkaMiddleware(BaseMiddleware[MaxoUpdate[Any]]):
    __slots__ = ("_container", "_extra_context")

    def __init__(
        self,
        container: AsyncContainer,
        extra_context: dict[Any, Any] | None = None,
    ) -> None:
        self._container = container
        self._extra_context = extra_context or {}

    async def __call__(
        self,
        update: MaxoUpdate[Any],
        ctx: Ctx,
        next: NextMiddleware[MaxoUpdate[Any]],
    ) -> Any:
        async with self._container(
            {
                MaxoUpdate[Any]: update,
                MaxoUpdate[type(update.update)]: update,  # type: ignore[misc]
                Ctx: ctx,
            }
            | self._extra_context,
        ) as container:
            ctx[CONTAINER_NAME] = container
            return await next(ctx)


class MaxoProvider(Provider):
    scope = Scope.REQUEST  # type: ignore[mutable-override]

    context = (
        from_context(provides=Bot)
        + from_context(provides=Dispatcher)
        + from_context(provides=UpdateContext)
        + from_context(provides=BaseStorage)
        + from_context(provides=FSMContext)
        + from_context(provides=RawState)
        + from_context(provides=MaxoUpdate[Any])
        + from_context(provides=MaxoUpdate[_UpdateT])
        + from_context(provides=Ctx)
    )
