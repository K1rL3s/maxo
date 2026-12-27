import asyncio
import inspect
from collections.abc import Awaitable, Callable, Coroutine, Mapping
from typing import Any, Generic, Protocol, TypeVar, cast, overload, runtime_checkable

from maxo.routing.ctx import Ctx
from maxo.routing.filters.logic import combine_filters
from maxo.routing.flags import resolve_handler_flags
from maxo.routing.interfaces.filter import Filter
from maxo.routing.interfaces.handler import Handler
from maxo.routing.signals.base import BaseSignal
from maxo.routing.utils.is_async_callable import is_async_callable

_SignalT = TypeVar("_SignalT", bound=BaseSignal)
_ReturnT_co = TypeVar("_ReturnT_co", covariant=True)


@runtime_checkable
class SignalHandlerFn(Protocol[_SignalT, _ReturnT_co]):  # type: ignore[misc]
    def __call__(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> _ReturnT_co | Awaitable[_ReturnT_co]: ...


class SignalHandler(Handler[_SignalT, _ReturnT_co], Generic[_SignalT, _ReturnT_co]):
    __slots__ = (
        "_awaitable",
        "_filter",
        "_flags",
        "_handler_fn",
        "_params",
        "_varkw",
    )

    @overload
    def __init__(
        self,
        handler_fn: Callable[..., Coroutine[Any, Any, _ReturnT_co]],
        *filters: Filter[_SignalT],
        flags: Mapping[str, Any] | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        handler_fn: Callable[..., _ReturnT_co],
        *filters: Filter[_SignalT],
        flags: Mapping[str, Any] | None = None,
    ) -> None: ...

    def __init__(
        self,
        handler_fn: SignalHandlerFn[_SignalT, _ReturnT_co],
        *filters: Filter[_SignalT],
        flags: Mapping[str, Any] | None = None,
    ) -> None:
        self._filter = combine_filters(*filters)
        self._handler_fn = handler_fn
        self._flags = resolve_handler_flags(handler_fn, filters, flags)
        self._awaitable = is_async_callable(handler_fn)
        spec = inspect.getfullargspec(inspect.unwrap(handler_fn))
        self._params = {*spec.args, *spec.kwonlyargs}
        self._varkw = spec.varkw is not None

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}"
            f"(handler_fn={self._handler_fn}, filter={self._filter})"
        )

    @property
    def flags(self) -> dict[str, Any]:
        self._flags.update(resolve_handler_flags(self._handler_fn))
        return self._flags

    def _prepare_kwargs(self, ctx: Ctx) -> dict[str, Any]:
        if self._varkw:
            return dict(ctx)

        return {k: ctx[k] for k in self._params if k in ctx}

    async def execute_filter(self, ctx: Ctx) -> bool:
        return await self._filter(ctx["update"], ctx)

    async def __call__(self, ctx: Ctx) -> _ReturnT_co:
        kwargs = self._prepare_kwargs(ctx)
        # _awaitable was detected when the handler was registered.
        if self._awaitable:
            async_handler = cast(
                Callable[..., Awaitable[_ReturnT_co]],
                self._handler_fn,
            )
            return await async_handler(**kwargs)
        sync_handler = cast(Callable[..., _ReturnT_co], self._handler_fn)
        return await asyncio.to_thread(sync_handler, **kwargs)
