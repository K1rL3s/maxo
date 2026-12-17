from unittest.mock import AsyncMock

import pytest
from unihttp.http import HTTPRequest

from maxo.bot import Bot
from maxo.bot.middlewares import AuthMiddleware, UserAgentMiddleware
from maxo.bot.middlewares.headers import CLIENT_HEADERS, USER_AGENT
from tests.constants import TOKEN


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
