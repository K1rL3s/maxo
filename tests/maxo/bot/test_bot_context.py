from contextlib import nullcontext
from unittest.mock import AsyncMock

import pytest

from maxo import Bot
from tests.conftest import bot_info_response


async def test_aenter_closes_client_when_me_fails(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    client = api_bot.client
    make_request.side_effect = RuntimeError("bad token")

    with pytest.raises(RuntimeError, match="bad token"):
        async with api_bot:
            pytest.fail("The body must not run when initialization fails")

    assert api_bot.client is not client


@pytest.mark.parametrize("auto_close", [True, False])
@pytest.mark.parametrize("fail_in", [None, "me", "body"])
async def test_context_closes_when_requested(
    api_bot: Bot,
    make_request: AsyncMock,
    auto_close: bool,
    fail_in: str | None,
) -> None:
    client = api_bot.client
    if fail_in == "me":
        make_request.side_effect = RuntimeError("me")
    else:
        make_request.return_value = bot_info_response()

    expected = pytest.raises(RuntimeError, match=fail_in) if fail_in else nullcontext()
    with expected:
        async with api_bot.context(auto_close=auto_close) as entered:
            assert entered is api_bot
            assert api_bot.client is client
            make_request.assert_awaited_once()
            if fail_in == "body":
                raise RuntimeError("body")

    assert (api_bot.client is not client) == auto_close
