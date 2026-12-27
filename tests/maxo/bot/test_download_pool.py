import asyncio

import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer

from maxo.bot import default_client
from tests.factories import make_bot


async def test_download_reuses_connection_until_bot_close() -> None:
    connections: list[asyncio.Transport] = []

    async def serve(request: web.Request) -> web.Response:
        assert request.transport is not None
        connections.append(request.transport)
        assert "Authorization" not in request.headers
        assert "X-API-Only" not in request.headers
        assert "Cookie" not in request.headers
        response = web.Response(body=b"file")
        response.set_cookie("download", "one")
        return response

    app = web.Application()
    app.router.add_get("/file", serve)
    async with (
        TestServer(app) as server,
        ClientSession(
            headers={"Authorization": "api", "X-API-Only": "yes"},
            cookies={"api": "private"},
        ) as api,
    ):
        url = str(server.make_url("/file").with_host("localhost"))
        bot = make_bot(client=default_client(session=api))
        try:
            await bot.download(url)
            await bot.download(url)
            assert connections[0] is connections[1]

            await bot.close()
            assert not api.closed
            async with asyncio.timeout(2):
                while not connections[0].is_closing():
                    await asyncio.sleep(0)

            await bot.download(url)
            assert connections[2] is not connections[0]
        finally:
            await bot.close()


@pytest.mark.parametrize("cancel_first", [False, True])
async def test_download_keeps_cookies_only_within_one_redirect_chain(
    cancel_first: bool,
) -> None:
    redirected = asyncio.Event()
    release = asyncio.Event()

    async def start(request: web.Request) -> web.Response:
        assert "Cookie" not in request.headers
        name = request.match_info["name"]
        response = web.HTTPFound(f"/file/{name}")
        response.set_cookie("ticket", name)
        raise response

    async def serve(request: web.Request) -> web.Response:
        if request.match_info["name"] == "first":
            redirected.set()
            await release.wait()
        return web.Response(text=request.cookies.get("ticket", "missing"))

    app = web.Application()
    app.router.add_get("/start/{name}", start)
    app.router.add_get("/file/{name}", serve)
    async with TestServer(app) as server:
        url = str(server.make_url("/start/").with_host("localhost"))
        bot = make_bot()
        try:
            async with asyncio.timeout(3), asyncio.TaskGroup() as group:
                first = group.create_task(bot.download(url + "first"))
                await redirected.wait()
                second = await bot.download(url + "second")
                if cancel_first:
                    first.cancel()
                release.set()
            third = await bot.download(url + "third")
        finally:
            release.set()
            await bot.close()

    assert first.cancelled() is cancel_first
    results = [(second, b"second"), (third, b"third")]
    if not cancel_first:
        results.append((first.result(), b"first"))
    for result, name in results:
        assert result is not None
        assert result.read() == name
