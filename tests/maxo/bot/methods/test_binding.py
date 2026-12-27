from typing import assert_type
from unittest.mock import patch

from maxo import Bot
from maxo.bot import default_client
from maxo.types import SimpleQueryResult
from tests.constants import TOKEN

from .conftest import response


def test_bot_does_not_expose_transport_hooks(bot: Bot) -> None:
    assert not hasattr(bot, "make_request")
    assert not hasattr(bot, "validate_response")


async def test_subclass_method_alias_uses_supplied_client() -> None:
    class ModerationBot(Bot):
        demote = Bot.delete_admin

    async with default_client() as client:
        bot = ModerationBot(TOKEN, client=client)
        reply = response({"success": True})
        with patch.object(client, "make_request", return_value=reply) as send:
            result = await bot.demote(chat_id=1, user_id=2)

    assert_type(result, SimpleQueryResult)
    assert result.success
    (call,) = send.await_args_list
    (request,) = call.args
    assert request.method == "delete"
    assert request.url == "chats/1/members/admins/2"
    assert request.header["Authorization"] == TOKEN
