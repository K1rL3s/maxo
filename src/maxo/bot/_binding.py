from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Sequence
    from typing import Protocol, Self, overload

    from unihttp.bind_method import MethodBinder
    from unihttp.clients.base import BaseSyncClient
    from unihttp.method import BaseMethod
    from unihttp.middlewares import AsyncMiddleware

    class _MethodCaller(Protocol):
        async def call_method[R](
            self,
            method: BaseMethod[R],
            *,
            middleware: Sequence[AsyncMiddleware] | None = None,
        ) -> R: ...

    class _MethodBinding[**P, R](MethodBinder[P, R, R]):
        @overload
        def __get__(self, instance: None, owner: type) -> Self: ...

        @overload
        def __get__(self, instance: BaseSyncClient, owner: type) -> Callable[P, R]: ...

        @overload
        def __get__(
            self,
            instance: _MethodCaller,
            owner: type,
        ) -> Callable[P, Awaitable[R]]: ...

        def __get__(self, instance: object, owner: type) -> object: ...

    def bind_method[**P, R](
        method_tp: Callable[P, BaseMethod[R]],
    ) -> _MethodBinding[P, R]: ...

else:
    from unihttp.bind_method import bind_method

__all__ = ("bind_method",)
