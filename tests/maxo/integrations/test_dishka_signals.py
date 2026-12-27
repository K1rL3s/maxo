from collections.abc import AsyncIterator

import pytest
from dishka import (
    AsyncContainer,
    FromDishka,
    Provider,
    Scope,
    make_async_container,
    provide,
)

from maxo import Ctx, Dispatcher, Router, flags
from maxo.errors import CycleRoutersError
from maxo.integrations.dishka import CONTAINER_NAME, inject, setup_dishka
from maxo.routing import MaxoUpdate
from maxo.routing.filters import BaseFilter
from maxo.routing.flags import get_flag
from maxo.routing.interfaces import NextMiddleware
from maxo.routing.signals import (
    AfterShutdown,
    AfterStartup,
    BaseSignal,
    BeforeShutdown,
    BeforeStartup,
)
from maxo.types import MessageRemoved
from tests.constants import NOW


class AppService: ...


class RequestService:
    closed = False


class Services(Provider):
    app = provide(AppService, scope=Scope.APP)

    @provide(scope=Scope.REQUEST)
    async def request(self) -> AsyncIterator[RequestService]:
        service = RequestService()
        yield service
        service.closed = True


@pytest.fixture
async def container() -> AsyncIterator[AsyncContainer]:
    container = make_async_container(Services())
    try:
        yield container
    finally:
        await container.close()


@pytest.mark.parametrize("setup_first", [False, True])
@pytest.mark.parametrize(
    ("auto_inject", "explicit"),
    [(False, True), (True, True), (True, False)],
)
async def test_signal_handlers_share_app_scope(
    container: AsyncContainer,
    setup_first: bool,
    auto_inject: bool,
    explicit: bool,
) -> None:
    dp = Dispatcher()
    app = await container.get(AppService)
    seen: list[BaseSignal] = []

    async def record(*, service: FromDishka[AppService], ctx: Ctx) -> None:
        assert service is app
        assert ctx[CONTAINER_NAME] is container
        seen.append(ctx["update"])

    if setup_first:
        setup_dishka(container, dp, auto_inject=auto_inject)

    handler = inject(record) if explicit else record
    dp.before_startup.handler(handler)
    dp.after_startup.handler(handler)
    dp.before_shutdown.handler(handler)
    dp.after_shutdown.handler(handler)

    if not setup_first:
        setup_dishka(container, dp, auto_inject=auto_inject)

    signals = [BeforeStartup(), AfterStartup(), BeforeShutdown(), AfterShutdown()]
    for signal in signals:
        await dp.feed_signal(signal)
    assert seen == signals


@pytest.mark.parametrize("stop_in_middleware", [False, True])
async def test_skipped_startup_keeps_injection_for_child_router(
    container: AsyncContainer,
    stop_in_middleware: bool,
) -> None:
    dp = Dispatcher(disable_fsm=True)
    router = Router()
    dp.include(router)
    requests: list[RequestService] = []
    apps: list[AppService] = []

    class RejectStartup(BaseFilter[BeforeStartup]):
        async def __call__(self, update: BeforeStartup, ctx: Ctx) -> bool:
            assert ctx[CONTAINER_NAME] is container
            return False

    if stop_in_middleware:

        @dp.before_startup.middleware.outer()
        async def stop(
            update: BeforeStartup,
            ctx: Ctx,
            next: NextMiddleware[BeforeStartup],
        ) -> None:
            assert ctx[CONTAINER_NAME] is container

    else:
        dp.before_startup.filter(RejectStartup())

    @router.before_startup()
    async def skipped() -> None:
        pytest.fail("Skipped signal reached child router")

    @router.message_removed()
    async def handle(_: MessageRemoved, service: FromDishka[RequestService]) -> None:
        requests.append(service)

    @router.after_shutdown()
    async def shutdown(service: FromDishka[AppService], ctx: Ctx) -> None:
        assert ctx[CONTAINER_NAME] is container
        apps.append(service)

    setup_dishka(container, dp, auto_inject=True)
    await dp.feed_signal(BeforeStartup())
    await dp.feed_signal(AfterStartup())
    for mid in ("one", "two"):
        update = MessageRemoved(chat_id=1, user_id=2, message_id=mid, timestamp=NOW)
        await dp.feed_update(MaxoUpdate(update=update))
        assert requests[-1].closed
    await dp.feed_signal(BeforeShutdown())
    await dp.feed_signal(AfterShutdown())

    first, second = requests
    assert first is not second
    assert apps == [await container.get(AppService)]


async def test_auto_inject_preserves_router_cycle_error(
    container: AsyncContainer,
) -> None:
    dp = Dispatcher()
    child = Router()
    dp.include(child)
    child.include(dp)
    setup_dishka(container, dp, auto_inject=True)

    with pytest.raises(CycleRoutersError):
        await dp.feed_signal(BeforeStartup())


async def test_auto_inject_preserves_signal_flags_and_filters(
    container: AsyncContainer,
) -> None:
    dp = Dispatcher()
    calls: list[str] = []

    class Ready(BaseFilter[BeforeStartup]):
        def update_handler_flags(self, flags: dict[str, object]) -> None:
            calls.append("register")

        async def __call__(self, update: BeforeStartup, ctx: Ctx) -> bool:
            calls.append("filter")
            return True

    @flags.startup
    @dp.before_startup(Ready())
    async def start(service: FromDishka[AppService], ctx: Ctx) -> None:
        assert get_flag(ctx, "startup") is True
        calls.append("start")

    setup_dishka(container, dp, auto_inject=True)
    await dp.feed_signal(BeforeStartup())
    assert calls == ["register", "filter", "start"]
