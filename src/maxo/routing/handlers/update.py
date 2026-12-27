import asyncio
import inspect
from collections.abc import Awaitable, Callable, Coroutine, Mapping
from typing import (
    Any,
    Concatenate,
    Generic,
    Protocol,
    TypeVar,
    cast,
    overload,
    runtime_checkable,
)

from maxo.routing.ctx import Ctx
from maxo.routing.filters.logic import combine_filters
from maxo.routing.flags import resolve_handler_flags
from maxo.routing.interfaces.filter import Filter
from maxo.routing.interfaces.handler import Handler
from maxo.routing.utils.is_async_callable import is_async_callable
from maxo.types.base import BaseUpdate

_UpdateT = TypeVar("_UpdateT", bound=BaseUpdate)
_ReturnT_co = TypeVar("_ReturnT_co", covariant=True)


@runtime_checkable
class UpdateHandlerFn(Protocol[_UpdateT, _ReturnT_co]):  # type: ignore[misc]
    def __call__(
        self,
        update: _UpdateT,
        /,
        *args: Any,
        **kwargs: Any,
    ) -> _ReturnT_co | Awaitable[_ReturnT_co]: ...


class UpdateHandler(
    Handler[_UpdateT, _ReturnT_co],
    Generic[_UpdateT, _ReturnT_co],
):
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
        handler_fn: Callable[
            Concatenate[_UpdateT, ...],
            Coroutine[Any, Any, _ReturnT_co],
        ],
        *filters: Filter[_UpdateT],
        flags: Mapping[str, Any] | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        handler_fn: Callable[Concatenate[_UpdateT, ...], _ReturnT_co],
        *filters: Filter[_UpdateT],
        flags: Mapping[str, Any] | None = None,
    ) -> None: ...

    def __init__(
        self,
        handler_fn: UpdateHandlerFn[_UpdateT, _ReturnT_co],
        *filters: Filter[_UpdateT],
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
        update = ctx.pop("update")
        kwargs = self._prepare_kwargs(ctx)
        ctx["update"] = update
        if self._awaitable:  # _awaitable was detected when the handler was registered
            async_handler = cast(
                Callable[Concatenate[_UpdateT, ...], Awaitable[_ReturnT_co]],
                self._handler_fn,
            )
            return await async_handler(update, **kwargs)
        sync_handler = cast(
            Callable[Concatenate[_UpdateT, ...], _ReturnT_co],
            self._handler_fn,
        )
        return await asyncio.to_thread(sync_handler, update, **kwargs)
