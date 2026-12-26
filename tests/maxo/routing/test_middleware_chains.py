import asyncio
from collections import defaultdict

from maxo import BaseMiddleware, Ctx, Dispatcher, Router
from maxo.routing.filters import AlwaysFalseFilter
from maxo.routing.interfaces import NextMiddleware
from maxo.routing.observers import UpdateObserver
from maxo.routing.sentinels import SkipHandler
from maxo.routing.signals import AfterStartup, BeforeShutdown, BeforeStartup
from maxo.types import MessageRemoved
from tests.constants import NOW


def removed(message_id: str) -> MessageRemoved:
    return MessageRemoved(chat_id=1, user_id=2, message_id=message_id, timestamp=NOW)


async def test_frozen_chains_share_callbacks_between_concurrent_requests() -> None:
    dp = Dispatcher(disable_fsm=True)
    child = Router()
    dp.include(child)
    seen: dict[str, list[str]] = defaultdict(list)
    callbacks: dict[str, list[NextMiddleware[MessageRemoved]]] = defaultdict(list)
    barrier = asyncio.Barrier(2)

    def trace(name: str) -> BaseMiddleware[MessageRemoved]:
        async def middleware(
            update: MessageRemoved,
            ctx: Ctx,
            next: NextMiddleware[MessageRemoved],
        ) -> object:
            seen[update.message_id].append(name)
            callbacks[update.message_id].append(next)
            return await next(ctx)

        return middleware

    async def skip(event: MessageRemoved) -> None:
        seen[event.message_id].append("skip")
        raise SkipHandler

    async def handle(event: MessageRemoved, ctx: Ctx) -> str:
        message_id = event.message_id
        await barrier.wait()
        assert event is ctx["update"]
        seen[message_id].append("handle")
        return message_id

    dp.message_removed.middleware.outer(trace("outer"))
    dp.message_removed.middleware.inner(trace("parent"))
    child.message_removed.middleware.inner(trace("child"))
    child.message_removed.handler(skip, AlwaysFalseFilter())
    child.message_removed.handler(skip)
    child.message_removed.handler(handle)
    await dp.feed_signal(BeforeStartup())

    async with asyncio.timeout(2):
        results = await asyncio.gather(
            dp.feed_update(removed("a")),
            dp.feed_update(removed("b")),
        )

    assert tuple(results) == ("a", "b")
    order = ["outer", "parent", "child", "skip", "parent", "child", "handle"]
    assert seen["a"] == seen["b"] == order
    assert callbacks["a"][1] is not callbacks["a"][3]
    for left, right in zip(callbacks["a"], callbacks["b"], strict=True):
        assert left is right


async def test_shutdown_allows_middleware_changes_before_restart() -> None:
    dp = Dispatcher(disable_fsm=True)
    observer = dp.message_removed

    @observer()
    async def handle(event: MessageRemoved) -> str:
        return event.message_id

    observer.middleware.outer(prefix("outer"))
    observer.middleware.inner(prefix("inner"))
    event = removed("handler")
    assert await dp.feed_update(event) == "outer inner handler"
    await dp.feed_signal(BeforeStartup())
    assert await dp.feed_update(event) == "outer inner handler"

    await dp.feed_signal(BeforeShutdown())
    observer.middleware.outer(prefix("new-outer"))
    observer.middleware.inner(prefix("new-inner"))
    expected = "outer new-outer inner new-inner handler"
    assert await dp.feed_update(event) == expected
    await dp.feed_signal(BeforeStartup())
    assert await dp.feed_update(event) == expected


async def test_replaced_observer_and_unregistered_handler() -> None:
    dp = Dispatcher(disable_fsm=True)
    replacement = UpdateObserver[MessageRemoved]()

    @dp.message_removed()
    async def original(event: MessageRemoved) -> str:
        return "original"

    @replacement()
    async def custom(event: MessageRemoved) -> str:
        return "custom"

    dp.message_removed.middleware.outer(prefix("outer"))
    dp.message_removed.middleware.inner(prefix("inner"))
    await dp.feed_signal(BeforeStartup())
    event = removed("a")
    assert await dp.feed_update(event) == "outer inner original"
    dp.observers[MessageRemoved] = replacement
    assert await dp.feed_update(event) == "custom"
    replacement.middleware.outer(prefix("new"))
    assert await dp.feed_update(event) == "new custom"
    ctx = Ctx({"update": event})
    result = await dp.message_removed.execute_handler(ctx, replacement.handlers[0])
    assert result == "inner custom"


async def test_frozen_signal_chains_visit_all_handlers_and_children() -> None:
    dp = Dispatcher(disable_fsm=True)
    child = Router()
    dp.include(child)
    seen: list[str] = []

    async def middleware(
        update: AfterStartup,
        ctx: Ctx,
        next: NextMiddleware[AfterStartup],
    ) -> object:
        seen.append("inner")
        return await next(ctx)

    async def first() -> None:
        seen.append("first")

    async def second() -> None:
        seen.append("second")

    dp.after_startup.middleware.inner(middleware)
    dp.after_startup.handler(first)
    dp.after_startup.handler(second)
    child.after_startup.handler(first)
    await dp.feed_signal(BeforeStartup())
    await dp.feed_signal(AfterStartup())
    assert seen == ["inner", "first", "inner", "second", "inner", "first"]


def prefix(name: str) -> BaseMiddleware[MessageRemoved]:
    async def middleware(
        update: MessageRemoved,
        ctx: Ctx,
        next: NextMiddleware[MessageRemoved],
    ) -> str:
        return f"{name} {await next(ctx)}"

    return middleware
