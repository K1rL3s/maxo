import logging

import pytest

from maxo import Ctx, Dispatcher, Router
from maxo.errors.state import StateError
from maxo.routing.events import ErrorEvent, MaxoUpdate
from maxo.routing.filters import ExceptionTypeFilter
from maxo.routing.interfaces import NextMiddleware
from maxo.routing.sentinels import UNHANDLED, CancelHandler, SkipHandler
from maxo.routing.signals import BeforeShutdown, BeforeStartup
from maxo.types import MessageRemoved
from tests.constants import NOW


@pytest.fixture
def update() -> MaxoUpdate[MessageRemoved]:
    return MaxoUpdate(
        update=MessageRemoved(timestamp=NOW, chat_id=1, user_id=2, message_id="m"),
        marker=42,
    )


async def test_child_router_receives_original_error_and_update(
    update: MaxoUpdate[MessageRemoved],
) -> None:
    dp = Dispatcher()
    router = Router()
    dp.include(router)
    error = ValueError("boom")

    async def fail(_: MessageRemoved) -> None:
        raise error

    async def handle(event: ErrorEvent[ValueError, MessageRemoved]) -> str:
        assert event.error is error
        assert event.update is update
        assert event.event is update.update
        return "recovered"

    router.message_removed.handler(fail)
    router.errors.handler(handle)
    await dp.feed_signal(BeforeStartup())

    assert await dp.feed_update(update) == "recovered"


@pytest.mark.parametrize("signal", [SkipHandler(), CancelHandler()])
async def test_control_flow_bypasses_error_handlers(
    update: MaxoUpdate[MessageRemoved],
    signal: SkipHandler | CancelHandler,
) -> None:
    dp = Dispatcher()

    async def stop(
        update: MaxoUpdate[MessageRemoved],
        ctx: Ctx,
        next: NextMiddleware[MaxoUpdate[MessageRemoved]],
    ) -> None:
        raise signal

    async def unexpected_error(event: ErrorEvent[Exception, MessageRemoved]) -> None:
        pytest.fail(f"Unexpected error event: {event.error!r}")

    dp.update.middleware.outer(stop)
    dp.errors.handler(unexpected_error)
    await dp.feed_signal(BeforeStartup())

    with pytest.raises(type(signal)) as raised:
        await dp.feed_update(update)
    assert raised.value is signal


async def test_feed_max_update_logs_unhandled_exception(
    update: MaxoUpdate[MessageRemoved],
    caplog: pytest.LogCaptureFixture,
) -> None:
    dp = Dispatcher()
    error = ValueError("boom")

    async def fail(_: MessageRemoved) -> None:
        raise error

    dp.message_removed.handler(fail)
    await dp.feed_signal(BeforeStartup())

    with caplog.at_level(logging.ERROR, logger="maxo.dispatcher"):
        assert await dp.feed_max_update(update) is UNHANDLED

    (record,) = [item for item in caplog.records if item.name == "maxo.dispatcher"]
    assert record.levelno == logging.ERROR
    assert record.exc_info is not None
    assert record.exc_info[1] is error
    assert "MessageRemoved" in record.getMessage()
    assert "marker=42" in record.getMessage()


async def test_error_filter_registration_is_locked_until_shutdown() -> None:
    dp = Dispatcher()
    router = Router()
    dp.include(router)
    await dp.feed_signal(BeforeStartup())

    with pytest.raises(StateError):
        router.errors.filter(ExceptionTypeFilter(ValueError))

    await dp.feed_signal(BeforeShutdown())
    router.errors.filter(ExceptionTypeFilter(ValueError))
