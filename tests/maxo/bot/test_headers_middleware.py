from unittest.mock import AsyncMock

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from unihttp.clients.base import BaseAsyncClient
from unihttp.http import HTTPRequest, HTTPResponse
from unihttp.middlewares import AsyncHandler, AsyncMiddleware

from maxo.bot import Bot, default_client
from maxo.bot.methods import GetMyInfo
from maxo.bot.middlewares import AuthMiddleware, UserAgentMiddleware
from maxo.bot.middlewares.headers import CLIENT_HEADERS, USER_AGENT
from maxo.serialization import get_retort
from tests.constants import TOKEN

BOT_INFO = {"first_name": "Test", "user_id": 1, "is_bot": True}


def _request(url: str) -> HTTPRequest:
    return HTTPRequest(
        url=url,
        method="GET",
        header={},
        path={},
        query={},
        body={},
        file={},
        form=None,
    )


async def _handle(request: HTTPRequest) -> HTTPRequest:
    next_handler = AsyncMock()
    await AuthMiddleware(TOKEN).handle(request, next_handler)
    (forwarded,) = next_handler.call_args.args
    assert isinstance(forwarded, HTTPRequest)
    return forwarded


@pytest.mark.parametrize("url", ["messages", "/me", "chats/1/members"])
async def test_token_goes_to_api_paths(url: str) -> None:
    request = _request(url)
    forwarded = await _handle(request)

    assert forwarded.header["Authorization"] == TOKEN
    assert "Authorization" not in request.header


@pytest.mark.parametrize(
    "url",
    [
        "https://fu.oneme.ru/api/upload.do?sig=1",
        "http://evil.test/file.bin",
        "//evil.test/file.bin",  # urljoin resolves it to another host too
    ],
)
async def test_token_never_goes_to_other_hosts(url: str) -> None:
    """An absolute URL bypasses `base_url` to another host: no token goes there,
    even if the request went through the API client by mistake."""
    request = await _handle(_request(url))

    assert "Authorization" not in request.header


async def test_explicit_header_is_kept() -> None:
    request = _request("messages")
    request.header["Authorization"] = "other"

    forwarded = await _handle(request)

    assert forwarded.header["Authorization"] == "other"


async def test_user_agent_is_set_and_explicit_one_kept() -> None:
    request = _request("messages")
    await UserAgentMiddleware().handle(request, AsyncMock())
    assert request.header["User-Agent"] == USER_AGENT
    for name, value in CLIENT_HEADERS.items():
        assert request.header[name] == value

    request = _request("messages")
    request.header["User-Agent"] = "custom"
    await UserAgentMiddleware().handle(request, AsyncMock())
    assert request.header["User-Agent"] == "custom"


def test_bot_chain_has_auth_and_user_agent() -> None:
    kinds = [type(m) for m in Bot(TOKEN).middleware]
    assert AuthMiddleware in kinds
    assert UserAgentMiddleware in kinds


class RequestHeaders(AsyncMiddleware):
    async def handle(
        self,
        request: HTTPRequest,
        next_handler: AsyncHandler,
    ) -> HTTPResponse[object]:
        request.header["user-agent"] = "request-agent"
        request.header["X-MAX-client-Name"] = ""
        return await next_handler(request)


async def test_request_headers_override_session_then_maxo_defaults() -> None:
    seen: list[dict[str, list[str]]] = []

    async def get_me(request: web.Request) -> web.Response:
        seen.append({key: request.headers.getall(key, []) for key in CLIENT_HEADERS})
        return web.json_response(BOT_INFO)

    app = web.Application()
    app.router.add_get("/me", get_me)
    headers = {
        "USER-agent": "session-agent",
        "x-max-client-name": "session-name",
        "X-Max-Client-Version": "",
        "x-max-CLIENT-runtime": "session-runtime",
    }
    async with TestServer(app) as server, ClientSession(headers=headers) as session:
        before = session.headers.copy()
        client = default_client(base_url=str(server.make_url("/")), session=session)
        bot = Bot(TOKEN, client=client)

        await bot.get_my_info()
        assert seen[-1] == {
            "User-Agent": ["session-agent"],
            "X-Max-Client-Name": ["session-name"],
            "X-Max-Client-Version": [""],
            "X-Max-Client-Runtime": ["session-runtime"],
        }
        assert session.headers == before

        del session.headers["X-Max-Client-Version"]
        session.headers["X-Max-Client-Runtime"] = "changed"
        before = session.headers.copy()
        await bot.call_method(GetMyInfo(), middleware=[RequestHeaders()])
        assert seen[-1] == {
            "User-Agent": ["request-agent"],
            "X-Max-Client-Name": [""],
            "X-Max-Client-Version": [CLIENT_HEADERS["X-Max-Client-Version"]],
            "X-Max-Client-Runtime": ["changed"],
        }
        assert session.headers == before

        session.headers.clear()
        await bot.get_my_info()
        assert seen[-1] == {name: [value] for name, value in CLIENT_HEADERS.items()}
        assert not session.headers


async def test_custom_client_keeps_request_headers_and_adds_missing_defaults() -> None:
    client = RecordingClient(
        base_url="https://example.invalid/",
        request_dumper=get_retort(),
        response_loader=get_retort(),
        middleware=[RequestHeaders()],
    )
    await Bot(TOKEN, client=client).get_my_info()

    assert client.headers == {
        "Authorization": TOKEN,
        "user-agent": "request-agent",
        "X-MAX-client-Name": "",
        "X-Max-Client-Version": CLIENT_HEADERS["X-Max-Client-Version"],
        "X-Max-Client-Runtime": CLIENT_HEADERS["X-Max-Client-Runtime"],
    }


class RecordingClient(BaseAsyncClient):
    async def make_request(self, request: HTTPRequest) -> HTTPResponse[object]:
        self.headers = request.header
        return HTTPResponse(
            status_code=200,
            headers={},
            cookies={},
            data=BOT_INFO,
            raw_response=None,
        )
