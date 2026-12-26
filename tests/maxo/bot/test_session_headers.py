from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from unihttp.clients.base import BaseAsyncClient
from unihttp.http import HTTPRequest, HTTPResponse
from unihttp.middlewares import AsyncHandler, AsyncMiddleware

from maxo import Bot
from maxo.bot import default_client
from maxo.bot.methods import GetMyInfo
from maxo.bot.middlewares.headers import CLIENT_HEADERS
from maxo.serialization import get_retort
from tests.constants import TOKEN

BOT_INFO = {"first_name": "Test", "user_id": 1, "is_bot": True}


class RequestHeaders(AsyncMiddleware):
    async def handle(
        self,
        request: HTTPRequest,
        next_handler: AsyncHandler,
    ) -> HTTPResponse[object]:
        request.header["user-agent"] = "request-agent"
        request.header["X-MAX-client-Name"] = "request-name"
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
            "X-Max-Client-Name": ["request-name"],
            "X-Max-Client-Version": [CLIENT_HEADERS["X-Max-Client-Version"]],
            "X-Max-Client-Runtime": ["changed"],
        }
        assert session.headers == before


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
        "X-MAX-client-Name": "request-name",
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
