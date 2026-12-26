from typing import assert_type
from unittest.mock import AsyncMock

from unihttp.clients.base import BaseAsyncClient

from maxo import Bot
from maxo.methods import DeleteAdmins
from maxo.types import SimpleQueryResult


def test_bot_does_not_expose_transport_hooks() -> None:
    bot = Bot("test")

    assert not hasattr(bot, "make_request")
    assert not hasattr(bot, "validate_response")


async def test_subclass_method_alias_uses_supplied_client() -> None:
    class ModerationBot(Bot):
        demote = Bot.delete_admin

    client = AsyncMock(spec=BaseAsyncClient)
    expected = SimpleQueryResult(success=True)
    client.call_method.return_value = expected
    bot = ModerationBot("test", client=client)

    result = await bot.demote(chat_id=1, user_id=2)

    assert_type(result, SimpleQueryResult)
    assert result is expected
    client.call_method.assert_awaited_once_with(
        DeleteAdmins(chat_id=1, user_id=2),
        middleware=bot.middleware,
    )
