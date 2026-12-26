from contextlib import nullcontext
from unittest.mock import AsyncMock

import pytest

from maxo import Bot


async def test_aenter_closes_client_when_me_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = AsyncMock()
    monkeypatch.setattr("maxo.bot.bot.default_client", lambda: client)
    bot = Bot("token")
    client.call_method.side_effect = RuntimeError("bad token")

    with pytest.raises(RuntimeError, match="bad token"):
        await bot.__aenter__()

    client.close.assert_awaited_once()


@pytest.mark.parametrize("auto_close", [True, False])
@pytest.mark.parametrize("fail_in", [None, "me", "body"])
async def test_context_closes_when_requested(
    monkeypatch: pytest.MonkeyPatch,
    auto_close: bool,
    fail_in: str | None,
) -> None:
    client = AsyncMock()
    monkeypatch.setattr("maxo.bot.bot.default_client", lambda: client)
    bot = Bot("token")
    if fail_in == "me":
        client.call_method.side_effect = RuntimeError("me")
    else:
        monkeypatch.setattr(bot, "me", AsyncMock())

    expected = pytest.raises(RuntimeError, match=fail_in) if fail_in else nullcontext()
    with expected:
        async with bot.context(auto_close=auto_close) as entered:
            assert entered is bot
            assert bot.client is client
            client.close.assert_not_awaited()
            if fail_in == "body":
                raise RuntimeError("body")

    assert client.close.await_count == int(auto_close)
