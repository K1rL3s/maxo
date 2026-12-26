import asyncio
import platform
from asyncio import CancelledError
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from unihttp.http import HTTPRequest, HTTPResponse
from unihttp.middlewares import AsyncHandler, AsyncMiddleware

from maxo import __version__
from maxo.bot import Bot, UploadConfig, UploadMethod, default_client
from maxo.bot.methods import GetSubscriptions
from maxo.errors import MaxBotBadRequestError, UnsubscribeError
from maxo.types import AttachmentPayload
from tests.conftest import bot_info_response, only_request, response
from tests.constants import BOT_ID, TOKEN
from tests.factories import make_bot
from tests.maxo.conftest import subscriptions_response

ONE = "https://one.example/webhook"
TWO = "https://two.example/webhook"
EXPECTED_HEADERS = {
    "Authorization": TOKEN,
    "User-Agent": f"Python/{platform.python_version()} maxo/{__version__}",
    "X-Max-Client-Name": "maxo",
    "X-Max-Client-Version": __version__,
    "X-Max-Client-Runtime": f"python{platform.python_version()}",
}


def test_bot_init() -> None:
    assert make_bot().token == TOKEN


def test_default_upload_config_is_not_shared() -> None:
    first = make_bot()
    second = make_bot()

    first.upload_config.method = UploadMethod.SINGLE

    assert second.upload_config.method is UploadMethod.AUTO
    assert first.upload_config is not second.upload_config


def test_explicit_upload_config_is_preserved() -> None:
    config = UploadConfig(method=UploadMethod.RESUMABLE)
    bot = make_bot(upload_config=config)

    assert bot.upload_config is config


async def test_bot_close_leaves_injected_client_open() -> None:
    async with ClientSession() as session:
        client = default_client(session=session)
        bot = make_bot(client=client)
        await bot.close()

        assert bot.client is client
        assert not session.closed
        await client.close()
        assert session.closed


async def test_closed_own_client_is_recreated(api_bot: Bot) -> None:
    first = api_bot.client
    with patch.object(first, "close", wraps=first.close) as close:
        await api_bot.close()
        await api_bot.close()

    close.assert_awaited_once()
    assert api_bot.client is not first


async def test_async_with_resolves_info_and_closes(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = bot_info_response()
    client = api_bot.client
    async with api_bot as bot:
        make_request.assert_awaited_once()
        assert (await bot.me()).user_id == BOT_ID

    make_request.assert_awaited_once()
    assert api_bot.client is not client


async def test_bot_call_method_does_not_fetch_bot_info(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = subscriptions_response(ONE)

    result = await api_bot.call_method(GetSubscriptions())

    assert [sub.url for sub in result.subscriptions] == [ONE]
    assert only_request(make_request).url == "subscriptions"


async def test_close_before_first_request_is_noop(api_bot: Bot) -> None:
    with patch("aiohttp.ClientSession") as session:
        await api_bot.close()

    session.assert_not_called()


async def test_client_access_never_hits_network(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    first = api_bot.client
    assert api_bot.client is first
    make_request.assert_not_awaited()


async def test_get_my_info_retries_after_previous_failure(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.side_effect = [
        response({"message": "boom"}, 400),
        bot_info_response(),
    ]

    with pytest.raises(MaxBotBadRequestError, match="boom"):
        await api_bot.get_my_info()

    assert (await api_bot.me()).user_id == BOT_ID


async def test_me_fetches_info_once_and_caches_it(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = bot_info_response()

    first = await api_bot.me()
    second = await api_bot.me()

    assert first is second
    assert first.user_id == BOT_ID
    make_request.assert_awaited_once()


async def test_concurrent_me_calls_api_once(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    async def slow_info(request: HTTPRequest) -> HTTPResponse[object]:
        await asyncio.sleep(0)
        return bot_info_response()

    make_request.side_effect = slow_info
    async with asyncio.timeout(2):
        results = await asyncio.gather(*(api_bot.me() for _ in range(5)))

    assert results[0].user_id == BOT_ID
    assert all(result is results[0] for result in results)
    make_request.assert_awaited_once()


@pytest.mark.parametrize("failed", [[ONE], [ONE, TWO]])
async def test_clear_subscriptions_reports_failed_urls(
    api_bot: Bot,
    make_request: AsyncMock,
    failed: list[str],
) -> None:
    completed: list[str] = []

    async def subscriptions(request: HTTPRequest) -> HTTPResponse[object]:
        if request.method == "get":
            return subscriptions_response(ONE, TWO)
        url = request.query["url"]
        if url in failed:
            return response({"message": f"failed {url}"}, 400)
        await asyncio.sleep(0)
        completed.append(url)
        return response({"success": True})

    make_request.side_effect = subscriptions

    with pytest.raises(ExceptionGroup) as exc_info:
        await api_bot.clear_subscriptions()

    assert completed == [url for url in (ONE, TWO) if url not in failed]
    errors = exc_info.value.exceptions
    assert sorted(e.url for e in errors if isinstance(e, UnsubscribeError)) == failed
    for error in errors:
        assert isinstance(error, UnsubscribeError)
        assert isinstance(error.error, MaxBotBadRequestError)
        assert error.error.message == f"failed {error.url}"
        assert error.__cause__ is error.error


@pytest.mark.parametrize("other_error", [False, True])
async def test_clear_subscriptions_does_not_wrap_cancellation(
    api_bot: Bot,
    make_request: AsyncMock,
    other_error: bool,
) -> None:
    async def subscriptions(request: HTTPRequest) -> HTTPResponse[object]:
        if request.method == "get":
            return (
                subscriptions_response(ONE, TWO)
                if other_error
                else subscriptions_response(ONE)
            )
        if request.query["url"] == ONE:
            raise CancelledError
        return response({"message": "boom"}, 400)

    make_request.side_effect = subscriptions

    with pytest.raises(BaseExceptionGroup) as exc_info:
        await api_bot.clear_subscriptions()

    assert not isinstance(exc_info.value, ExceptionGroup)
    errors = exc_info.value.exceptions
    assert sum(isinstance(e, CancelledError) for e in errors) == 1
    assert len(errors) == (2 if other_error else 1)
    if other_error:
        error = next(e for e in errors if isinstance(e, UnsubscribeError))
        assert error.url == TWO
        assert isinstance(error.error, MaxBotBadRequestError)


async def test_get_my_info_always_hits_network(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.side_effect = [bot_info_response("Old"), bot_info_response("New")]

    assert (await api_bot.get_my_info()).first_name == "Old"
    assert (await api_bot.get_my_info()).first_name == "New"


async def test_clear_subscriptions_propagates_get_subscriptions_error(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": "boom"}, 400)
    with pytest.raises(MaxBotBadRequestError, match="boom"):
        await api_bot.clear_subscriptions()

    make_request.assert_awaited_once()


@pytest.mark.parametrize(
    ("method_name", "kwargs"),
    [
        ("add_members", {"chat_id": 1, "user_ids": [2]}),
        ("delete_chat", {"chat_id": 1}),
        ("edit_bot_info", {"first_name": "Bot"}),
        ("get_chat_by_link", {"chat_link": "channel"}),
        ("get_chats", {}),
    ],
)
async def test_deprecated_method_warns_at_caller(
    api_bot: Bot,
    make_request: AsyncMock,
    method_name: str,
    kwargs: dict[str, object],
) -> None:
    make_request.return_value = response({"message": "unsupported"}, 400)
    with (
        pytest.warns(DeprecationWarning, match="MAX") as record,
        pytest.raises(MaxBotBadRequestError, match="unsupported"),
    ):
        await getattr(api_bot, method_name)(**kwargs)

    assert record[0].filename == __file__


@pytest.mark.parametrize(
    ("active_urls", "removed", "kept"),
    [
        (None, [ONE, TWO], []),
        (ONE, [TWO], [ONE]),
        ("https://missing.example/webhook", [ONE, TWO], []),
        ([ONE], [TWO], [ONE]),
        ([ONE, TWO], [], [ONE, TWO]),
    ],
)
async def test_clear_subscriptions(
    api_bot: Bot,
    make_request: AsyncMock,
    active_urls: str | list[str] | None,
    removed: list[str],
    kept: list[str],
) -> None:
    make_request.side_effect = [
        subscriptions_response(ONE, TWO),
        *(response({"success": True}) for _ in removed),
    ]

    result = await api_bot.clear_subscriptions(active_urls=active_urls)

    lookup, *deletes = [call.args[0] for call in make_request.await_args_list]
    assert (lookup.method, lookup.url) == ("get", "subscriptions")
    assert all((req.method, req.url) == ("delete", "subscriptions") for req in deletes)
    assert sorted(req.query["url"] for req in deletes) == removed
    assert [item.url for item in result.removed] == removed
    assert [item.url for item in result.kept] == kept


async def test_clear_subscriptions_handles_an_empty_list(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = subscriptions_response()

    result = await api_bot.clear_subscriptions()

    make_request.assert_awaited_once()
    assert result.removed == []
    assert result.kept == []


async def test_bot_sends_token_and_client_headers(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = bot_info_response()

    await api_bot.get_my_info()

    request = only_request(make_request)
    assert (request.method, request.url) == ("get", "me")
    assert EXPECTED_HEADERS.items() <= request.header.items()


async def test_download_goes_to_file_host_without_token(tmp_path: Path) -> None:
    seen: dict[str, str] = {}

    async def handler(request: web.Request) -> web.Response:
        seen.update(request.headers)
        return web.Response(body=b"payload")

    app = web.Application()
    app.router.add_get("/file.bin", handler)
    async with TestServer(app) as server:
        bot = make_bot()
        url = str(server.make_url("/file.bin"))

        result = await bot.download(url)
        await bot.download(url, destination=tmp_path / "file.bin")
        from_payload = await bot.download(AttachmentPayload(url=url))

    assert result is not None
    assert result.read() == b"payload"
    assert from_payload is not None
    assert from_payload.read() == b"payload"
    assert (tmp_path / "file.bin").read_bytes() == b"payload"
    assert "Authorization" not in seen
    assert seen["X-Max-Client-Name"] == "maxo"


async def test_call_method_stream_is_not_supported() -> None:
    with pytest.raises(NotImplementedError, match=r"bot\.download"):
        await make_bot().call_method_stream(MagicMock())


async def test_none_middlewares_preserves_defaults(make_request: AsyncMock) -> None:
    make_request.return_value = bot_info_response()
    async with Bot(TOKEN, middleware=None):
        headers = only_request(make_request).header
        assert EXPECTED_HEADERS.items() <= headers.items()


async def test_deprecated_start_returns_cached_bot_info(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.side_effect = [bot_info_response()]
    info = await api_bot.me()

    with pytest.warns(DeprecationWarning, match=r"bot\.me"):
        assert await api_bot.start() is info  # type: ignore[deprecated]


class ReadMeMiddleware(AsyncMiddleware):
    def __init__(self, bot: Bot) -> None:
        self.bot = bot
        self.names: list[str] = []

    async def handle(
        self,
        request: HTTPRequest,
        next_handler: AsyncHandler,
    ) -> HTTPResponse[object]:
        self.names.append((await self.bot.me()).first_name)
        return await next_handler(request)


async def test_get_my_info_does_not_deadlock_when_middleware_reads_me(
    make_request: AsyncMock,
) -> None:
    client = default_client()
    bot = Bot(TOKEN, client=client)
    make_request.side_effect = [bot_info_response("Old"), bot_info_response("New")]
    middleware = ReadMeMiddleware(bot)

    try:
        assert (await bot.me()).first_name == "Old"
        bot.middleware.insert(0, middleware)

        async with asyncio.timeout(1):
            fresh = await bot.get_my_info()
            assert middleware.names == ["Old"]
            assert fresh.first_name == "New"
            assert (await bot.me()).first_name == "New"
        assert make_request.await_count == 2
    finally:
        await client.close()
