import asyncio
import logging
from time import monotonic, time
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock

import pytest
from adaptix.load_error import LoadError
from unihttp.http import HTTPRequest, HTTPResponse

from maxo import Bot, Dispatcher
from maxo.errors import UnsubscribeError
from maxo.omit import Omittable, Omitted
from maxo.routing import MaxoUpdate
from maxo.transport.long_polling import LongPolling
from maxo.types import MessageCreated
from tests.conftest import FAST_BACKOFF, bot_info_response, response
from tests.factories import make_bot
from tests.maxo.conftest import (
    RETRY_BACKOFF,
    assert_retry_delays,
    subscriptions_response,
    update_data,
)

if TYPE_CHECKING:
    from unihttp.clients.base import BaseAsyncClient

URL = "https://example.test/webhook"


def serve(
    make_request: AsyncMock,
    *responses: HTTPResponse[object] | Exception,
    delivered: asyncio.Event | None = None,
    attempts: list[float] | None = None,
) -> list[HTTPRequest]:
    requests: list[HTTPRequest] = []
    remaining = iter(responses)

    async def send(request: HTTPRequest) -> HTTPResponse[object]:
        requests.append(request)
        if attempts is not None and request.url == "updates":
            attempts.append(monotonic())
        item = next(remaining, None)
        if item is None:
            if request.url != "updates":
                pytest.fail(f"Unexpected request to {request.url}")
            if delivered is not None:
                await delivered.wait()
            raise KeyboardInterrupt
        if isinstance(item, Exception):
            raise item
        return item

    make_request.side_effect = send
    return requests


@pytest.fixture
def dispatcher() -> Dispatcher:
    dp = Dispatcher()

    @dp.message_created()
    async def handler(update: MessageCreated) -> None: ...

    return dp


@pytest.mark.parametrize(
    ("error", "markers", "logged"),
    [
        (LoadError("bad update"), [10, 11, 12], "Ошибка загрузки"),
        (LoadError("bad update"), [None, None, None], "Ошибка загрузки"),
        (ValueError("temporary"), [10, 10, 10], "Failed to fetch updates - ValueError"),
    ],
)
async def test_polling_recovers_after_failure(
    api_bot: Bot,
    make_request: AsyncMock,
    caplog: pytest.LogCaptureFixture,
    error: Exception,
    markers: list[int | None],
    logged: str,
) -> None:
    caplog.set_level(logging.INFO)
    dp = Dispatcher()
    delivered = asyncio.Event()
    messages: list[MaxoUpdate[MessageCreated]] = []
    attempts: list[float] = []

    @dp.update()
    async def handler(update: MaxoUpdate[MessageCreated]) -> None:
        messages.append(update)
        delivered.set()

    requests = serve(
        make_request,
        bot_info_response(),
        subscriptions_response(),
        error,
        error,
        response({"marker": 42, "updates": [update_data("recovered")]}),
        delivered=delivered,
        attempts=attempts,
    )

    async with asyncio.timeout(2):
        await dp.start_polling(
            api_bot,
            backoff_config=RETRY_BACKOFF,
            marker=markers[0],
            types=["message_created"],
        )

    queries = [req.query for req in requests if req.url == "updates"]
    assert [query.get("marker") for query in queries] == [*markers, 42]
    if markers[0] is None:
        assert all("marker" not in query for query in queries[:-1])
    (received,) = messages
    assert received.marker == 42
    assert received.update.timestamp.timestamp() == 1
    assert received.update.message.body.text == "recovered"
    assert logged in caplog.text
    if markers[1] == markers[0]:
        assert_retry_delays(attempts[:3])
        assert "Connection established" in caplog.text
    else:
        assert "Sleep for" not in caplog.text


@pytest.mark.parametrize(
    ("types", "expected"),
    [
        (Omitted(), "message_created"),
        ([], "message_created"),
        (["bot_started", "message_callback"], "bot_started,message_callback"),
    ],
)
async def test_start_selects_update_types(
    api_bot: Bot,
    make_request: AsyncMock,
    dispatcher: Dispatcher,
    types: Omittable[list[str]],
    expected: str,
) -> None:
    requests = serve(make_request, bot_info_response(), subscriptions_response())

    async with asyncio.timeout(2):
        await LongPolling(dispatcher).start(api_bot, types=types)

    assert requests[-1].url == "updates"
    assert requests[-1].query == {"timeout": 30, "limit": 100, "types": expected}


@pytest.mark.parametrize("auto_close_bot", [True, False])
async def test_start_keeps_bot_open_through_shutdown(
    api_bot: Bot,
    make_request: AsyncMock,
    dispatcher: Dispatcher,
    auto_close_bot: bool,
) -> None:
    client = api_bot.client
    requests = serve(make_request, bot_info_response(), subscriptions_response())
    signals: list[str] = []

    @dispatcher.before_startup()
    async def before_startup() -> None:
        assert not requests
        signals.append("before_startup")

    @dispatcher.after_startup()
    async def after_startup() -> None:
        assert [req.url for req in requests] == ["me", "subscriptions"]
        signals.append("after_startup")

    @dispatcher.before_shutdown()
    async def before_shutdown() -> None:
        signals.append("before_shutdown")

    @dispatcher.after_shutdown()
    async def after_shutdown(bot: Bot) -> None:
        assert bot is api_bot
        assert bot.client is client
        signals.append("after_shutdown")

    async with asyncio.timeout(2):
        await LongPolling(dispatcher).start(api_bot, auto_close_bot=auto_close_bot)

    assert signals == [
        "before_startup",
        "after_startup",
        "before_shutdown",
        "after_shutdown",
    ]
    assert (api_bot.client is not client) == auto_close_bot


async def test_start_polling_passes_options_and_workflow_data(
    api_bot: Bot,
    make_request: AsyncMock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    dp = Dispatcher()
    client = api_bot.client
    delivered = asyncio.Event()
    messages: list[tuple[str | None, str]] = []

    @dp.message_created()
    async def handler(update: MessageCreated, extra: str) -> None:
        messages.append((update.message.body.text, extra))
        delivered.set()

    updates = [
        update_data("pending"),
        update_data("fresh", timestamp=int((time() + 60) * 1000)),
    ]
    requests = serve(
        make_request,
        bot_info_response(),
        subscriptions_response(URL),
        response({"success": True}),
        response({"marker": 42, "updates": updates}),
        delivered=delivered,
    )

    @dp.after_startup()
    async def verify_cleanup() -> None:
        assert requests[-1].method == "delete"
        assert requests[-1].query == {"url": URL}

    async with asyncio.timeout(2):
        await dp.start_polling(
            api_bot,
            timeout=5,
            limit=10,
            types=["message_created", "bot_started"],
            auto_close_bot=False,
            drop_pending_updates=True,
            clear_subscriptions=True,
            backoff_config=FAST_BACKOFF,
            extra="context",
        )

    assert [(req.method, req.url) for req in requests] == [
        ("get", "me"),
        ("get", "subscriptions"),
        ("delete", "subscriptions"),
        ("get", "updates"),
        ("get", "updates"),
    ]
    assert requests[2].query == {"url": URL}
    assert requests[3].query == {
        "timeout": 5,
        "limit": 10,
        "types": "message_created,bot_started",
    }
    assert requests[4].query["marker"] == 42
    assert messages == [("fresh", "context")]
    assert "Удалено WebHook-подписок" in caplog.text
    assert URL in caplog.text
    assert not [
        record for record in caplog.records if record.levelno >= logging.WARNING
    ]
    assert api_bot.client is client


@pytest.mark.parametrize("use_dispatcher", [True, False])
def test_run_clears_subscriptions(
    make_request: AsyncMock,
    use_dispatcher: bool,
) -> None:
    dp = Dispatcher()
    requests = serve(
        make_request,
        bot_info_response(),
        subscriptions_response(URL),
        response({"success": True}),
    )

    bot = make_bot()
    clients: list[BaseAsyncClient] = []

    @dp.after_shutdown()
    async def remember_client() -> None:
        clients.append(bot.client)

    async def check_and_close() -> None:
        try:
            assert clients == [bot.client]
        finally:
            await bot.close()

    run = dp.run_polling if use_dispatcher else LongPolling(dp).run
    run(bot, timeout=7, clear_subscriptions=True, auto_close_bot=False)
    asyncio.run(check_and_close())

    assert [(req.method, req.url) for req in requests] == [
        ("get", "me"),
        ("get", "subscriptions"),
        ("delete", "subscriptions"),
        ("get", "updates"),
    ]
    assert requests[2].query == {"url": URL}
    assert requests[3].query == {"timeout": 7, "limit": 100}


async def test_start_polling_without_handlers_requests_all_updates(
    api_bot: Bot,
    make_request: AsyncMock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    requests = serve(make_request, bot_info_response(), subscriptions_response())

    async with asyncio.timeout(2):
        await Dispatcher().start_polling(api_bot)

    assert requests[-1].url == "updates"
    assert "types" not in requests[-1].query
    assert "Не найдено ни одного обработчика" in caplog.text


async def test_failed_cleanup_prevents_after_startup_and_polling(
    api_bot: Bot,
    make_request: AsyncMock,
    dispatcher: Dispatcher,
) -> None:
    signals: list[str] = []

    @dispatcher.before_startup()
    async def before() -> None:
        signals.append("before")

    @dispatcher.after_startup()
    async def after() -> None:
        signals.append("after")

    requests = serve(
        make_request,
        bot_info_response(),
        subscriptions_response(URL),
        response({"message": "boom"}, 400),
    )
    async with asyncio.timeout(2):
        with pytest.raises(ExceptionGroup) as exc_info:
            await LongPolling(dispatcher).start(api_bot, clear_subscriptions=True)

    (error,) = exc_info.value.exceptions
    assert isinstance(error, UnsubscribeError)
    assert error.url == URL
    assert signals == ["before"]
    assert all(req.url != "updates" for req in requests)


@pytest.mark.parametrize(
    ("subscriptions", "warning"),
    [
        (subscriptions_response(URL), "clear_subscriptions=True"),
        (subscriptions_response(), None),
        (RuntimeError("API unavailable"), "API unavailable"),
    ],
)
async def test_start_checks_subscriptions_without_removing_them(
    api_bot: Bot,
    make_request: AsyncMock,
    dispatcher: Dispatcher,
    caplog: pytest.LogCaptureFixture,
    subscriptions: HTTPResponse[object] | Exception,
    warning: str | None,
) -> None:
    requests = serve(make_request, bot_info_response(), subscriptions)

    async with asyncio.timeout(2):
        await LongPolling(dispatcher).start(api_bot)

    assert [(req.method, req.url) for req in requests] == [
        ("get", "me"),
        ("get", "subscriptions"),
        ("get", "updates"),
    ]
    if warning is None:
        assert not [
            record for record in caplog.records if record.levelno >= logging.WARNING
        ]
    else:
        assert warning in caplog.text
        assert "WebHook-подписки" in caplog.text


@pytest.mark.parametrize("auto_close_bot", [True, False])
async def test_start_me_failure_occurs_after_before_startup(
    api_bot: Bot,
    make_request: AsyncMock,
    dispatcher: Dispatcher,
    auto_close_bot: bool,
) -> None:
    client = api_bot.client
    signals: list[str] = []

    @dispatcher.before_startup()
    async def before() -> None:
        signals.append("before")

    @dispatcher.after_startup()
    async def after() -> None:
        signals.append("after")

    requests = serve(make_request, RuntimeError("unavailable"))
    async with asyncio.timeout(2):
        with pytest.raises(RuntimeError, match="unavailable"):
            await LongPolling(dispatcher).start(api_bot, auto_close_bot=auto_close_bot)

    assert [req.url for req in requests] == ["me"]
    assert signals == ["before"]
    assert (api_bot.client is not client) == auto_close_bot


def test_run_polling_uses_custom_backoff(
    dispatcher: Dispatcher,
    make_request: AsyncMock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    requests = serve(
        make_request,
        bot_info_response(),
        subscriptions_response(),
        ValueError("temporary"),
    )

    dispatcher.run_polling(make_bot(), backoff_config=FAST_BACKOFF)

    assert [req.url for req in requests[-2:]] == ["updates", "updates"]
    assert f"Sleep for {FAST_BACKOFF.min_delay:f} seconds" in caplog.text
