from functools import partial
from unittest.mock import AsyncMock

import pytest

from maxo import Ctx, Dispatcher, Router
from maxo.errors import CycleRoutersError
from maxo.errors.state import StateError
from maxo.routing.filters import AlwaysFalseFilter
from maxo.routing.interfaces import NextMiddleware
from maxo.routing.signals import BeforeShutdown, BeforeStartup
from maxo.types import MessageRemoved
from tests.constants import NOW


@pytest.mark.parametrize("filter_root", [True, False])
async def test_signal_filters_only_skip_user_hooks(filter_root: bool) -> None:
    dp = Dispatcher()
    branch = Router("branch")
    leaf = Router("leaf")
    sibling = Router("sibling")
    dp.include(branch, sibling)
    branch.include(leaf)
    blocked = dp if filter_root else branch
    blocked.before_startup.filter(AlwaysFalseFilter())
    blocked.before_shutdown.filter(AlwaysFalseFilter())

    routers = (dp, branch, leaf, sibling)
    calls: list[str] = []

    async def hook(name: str) -> None:
        calls.append(name)

    for router in routers:
        router.before_startup.handler(partial(hook, router.name))
        router.before_shutdown.handler(partial(hook, router.name))

    expected = [] if filter_root else [dp.name, sibling.name]
    middleware = AsyncMock()
    await dp.feed_signal(BeforeStartup())
    assert calls == expected
    for router in routers:
        with pytest.raises(StateError):
            router.include(Router())
        with pytest.raises(StateError):
            router.message_removed.filter(AlwaysFalseFilter())
        with pytest.raises(StateError):
            router.before_shutdown.handler(partial(hook, "late"))
        with pytest.raises(StateError):
            router.message_removed.middleware.inner.add(middleware)
        with pytest.raises(StateError):
            router.message_removed.middleware.outer.add(middleware)

    calls.clear()
    await dp.feed_update(BeforeShutdown())
    assert calls == expected
    for router in routers:
        router.include(Router())
        router.message_removed.filter(AlwaysFalseFilter())
        router.before_shutdown.handler(partial(hook, "late"))
        router.message_removed.middleware.inner.add(middleware)
        router.message_removed.middleware.outer.add(middleware)


async def test_filtered_startup_resolves_inherited_middleware() -> None:
    dp = Dispatcher()
    child = Router()
    dp.include(child)
    dp.before_startup.filter(AlwaysFalseFilter())
    calls: list[str] = []

    @dp.message_removed.middleware()
    async def inherited(
        update: MessageRemoved,
        ctx: Ctx,
        next: NextMiddleware[MessageRemoved],
    ) -> None:
        calls.append("middleware")
        await next(ctx)

    @child.message_removed()
    async def handler(update: MessageRemoved) -> None:
        calls.append("handler")

    await dp.feed_update(BeforeStartup())
    await dp.feed_update(
        MessageRemoved(chat_id=1, message_id="mid", user_id=2, timestamp=NOW),
    )

    assert calls == ["middleware", "handler"]


async def test_filtered_startup_still_rejects_cycles() -> None:
    dp = Dispatcher()
    dp.include(dp)
    dp.before_startup.filter(AlwaysFalseFilter())

    with pytest.raises(CycleRoutersError):
        await dp.feed_signal(BeforeStartup())


@pytest.mark.parametrize("direct", [False, True])
async def test_shutdown_unlocks_started_subtree_before_outer_middleware(
    direct: bool,
) -> None:
    dp = Dispatcher()
    branch = Router()
    leaf = Router()
    dp.include(branch)
    branch.include(leaf)
    await leaf.trigger(Ctx({"update": BeforeStartup()}))
    with pytest.raises(StateError):
        leaf.include(Router())

    entry = branch if direct else dp

    @entry.before_shutdown.middleware.outer()
    async def stop(
        update: BeforeShutdown,
        ctx: Ctx,
        next: NextMiddleware[BeforeShutdown],
    ) -> None:
        leaf.include(Router())

    if direct:
        await branch.trigger(Ctx({"update": BeforeShutdown()}))
    else:
        await dp.feed_signal(BeforeShutdown())
    assert len(leaf.children_routers) == 1


async def test_standalone_router_stops_at_cycle_before_filter() -> None:
    router = Router()
    router.include(router)
    router.before_startup.filter(AlwaysFalseFilter())

    await router.trigger(Ctx({"update": BeforeStartup()}))

    with pytest.raises(StateError):
        router.include(Router())


async def test_registered_signal_subclasses_control_lifecycle() -> None:
    class Start(BeforeStartup): ...

    class Stop(BeforeShutdown): ...

    dp = Dispatcher()
    dp.observers[Start] = dp.before_startup
    dp.observers[Stop] = dp.before_shutdown

    await dp.feed_signal(Start())
    with pytest.raises(StateError):
        dp.include(Router())
    await dp.feed_signal(Stop())
    dp.include(Router())
