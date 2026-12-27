import asyncio
from collections.abc import Callable
from typing import TypeVar

from maxo.routing.ctx import Ctx
from maxo.routing.filters.base import BaseFilter
from maxo.types.base import BaseUpdate

_UpdateT = TypeVar("_UpdateT", bound=BaseUpdate)


class SyncFilter(BaseFilter[_UpdateT]):
    __slots__ = ("_exceptions_as_false", "_func", "_run_in_thread")

    def __init__(
        self,
        func: Callable[[_UpdateT], bool],
        *,
        run_in_thread: bool = False,
        exceptions_as_false: bool = True,
    ) -> None:
        self._func = func
        self._run_in_thread = run_in_thread
        self._exceptions_as_false = exceptions_as_false

    async def __call__(self, update: _UpdateT, ctx: Ctx) -> bool:
        try:
            if self._run_in_thread:
                return await asyncio.to_thread(self._func, update)
            return self._func(update)
        except Exception:
            if self._exceptions_as_false:
                return False
            raise
