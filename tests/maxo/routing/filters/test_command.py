import re
from typing import Any, cast

import pytest

from maxo import Bot, Ctx
from maxo.enums import ChatType, MessageLinkType
from maxo.routing.filters.command import Command, CommandException, CommandObject
from maxo.types import (
    BotCommand,
    LinkedMessage,
    Message,
    MessageBody,
    MessageCreated,
    Recipient,
)
from tests.constants import NOW


class BotInfoStub:
    username = "maxobot"


class BotStub:
    info = BotInfoStub()

    async def me(self) -> BotInfoStub:
        return self.info


def make_bot() -> Bot:
    return cast(Bot, BotStub())


def make_message_update(text: str | None) -> MessageCreated:
    return MessageCreated(
        timestamp=NOW,
        message=Message(
            body=MessageBody(mid="mid", seq=1, text=text),
            recipient=Recipient(chat_type=ChatType.DIALOG, user_id=1),
            timestamp=NOW,
        ),
    )


def test_command_object_text_and_mention() -> None:
    command = CommandObject(
        prefix="/",
        command="start",
        mention="maxobot",
        args="payload",
    )

    assert command.mentioned is True
    assert command.text == "/start@maxobot payload"


def test_command_rejects_empty_commands() -> None:
    with pytest.raises(ValueError, match="At least one command"):
        Command()


def test_command_rejects_invalid_commands_container() -> None:
    invalid_commands = cast(Any, object())

    with pytest.raises(TypeError, match="Command filter only supports"):
        Command(commands=invalid_commands)


def test_command_rejects_invalid_command_item() -> None:
    with pytest.raises(TypeError, match="Command filter only supports"):
        Command(cast(BotCommand, object()))


async def test_command_call_stores_command_in_ctx() -> None:
    ctx = Ctx({"bot": make_bot()})
    command_filter = Command("start")

    assert await command_filter(make_message_update("/start payload"), ctx) is True
    assert ctx["command"] == CommandObject(
        prefix="/",
        command="start",
        args="payload",
    )


async def test_command_call_returns_false_for_missing_text() -> None:
    ctx = Ctx({"bot": make_bot()})

    assert await Command("start")(make_message_update(None), ctx) is False
    assert "command" not in ctx


async def test_command_validates_case_prefix_mention_and_regex() -> None:
    command_filter = Command(
        "start",
        re.compile(r"item_(\d+)"),
        commands=BotCommand(name="help"),
        prefix="/!",
        ignore_case=True,
    )

    assert str(command_filter).startswith("Command(")

    command = await command_filter.parse_command("/START@maxobot", make_bot())
    assert command.command == "START"

    regex_command = await command_filter.parse_command("!item_42", make_bot())
    assert regex_command.regexp_match is not None
    assert regex_command.regexp_match.group(1) == "42"

    help_command = await command_filter.parse_command("/HELP", make_bot())
    assert help_command.command == "HELP"


async def test_command_rejects_wrong_prefix_mention_and_name() -> None:
    command_filter = Command("start")

    with pytest.raises(CommandException, match="Invalid command prefix"):
        await command_filter.parse_command("!start", make_bot())

    with pytest.raises(CommandException, match="Mention did not match"):
        await command_filter.parse_command("/start@otherbot", make_bot())

    with pytest.raises(CommandException, match="Command did not match"):
        await command_filter.parse_command("/help", make_bot())


async def test_command_can_ignore_mention() -> None:
    command = await Command("start", ignore_mention=True).parse_command(
        "/start@otherbot",
        make_bot(),
    )

    assert command.mention == "otherbot"


async def test_command_without_bot_rejects_only_mention() -> None:
    command_filter = Command("start")

    assert await command_filter(make_message_update("/start"), Ctx({})) is True
    assert await command_filter(make_message_update("/start@maxobot"), Ctx({})) is False


def make_linked_update(link_type: MessageLinkType, text: str | None) -> MessageCreated:
    update = make_message_update(None)
    update.message.link = LinkedMessage(
        type=link_type,
        message=MessageBody(mid="linked", seq=2, text=text),
    )
    return update


@pytest.mark.parametrize(
    ("own_text", "expected_args"),
    [(None, "10"), ("", "10"), ("/ban 20", "20")],
)
async def test_command_prefers_own_text_over_forward(
    own_text: str | None,
    expected_args: str,
) -> None:
    ctx = Ctx({})
    update = make_linked_update(MessageLinkType.FORWARD, "/ban 10")
    update.message.body.text = own_text

    assert await Command("ban")(update, ctx) is True
    assert ctx["command"] == CommandObject(
        prefix="/",
        command="ban",
        args=expected_args,
    )


async def test_command_ignores_text_of_replied_message() -> None:
    ctx = Ctx({"bot": make_bot()})
    update = make_linked_update(MessageLinkType.REPLY, "/ban 10")

    assert await Command("ban")(update, ctx) is False
    assert "command" not in ctx


async def test_command_accepts_leading_bot_mention() -> None:
    ctx = Ctx({"bot": make_bot()})

    assert await Command("start")(make_message_update("@maxobot /start payload"), ctx)
    assert ctx["command"] == CommandObject(
        prefix="/",
        command="start",
        mention="maxobot",
        args="payload",
    )


@pytest.mark.parametrize("text", ["@otherbot /start", "@maxobot", "@maxobot start"])
async def test_command_rejects_leading_mention_mismatch(text: str) -> None:
    ctx = Ctx({"bot": make_bot()})

    assert await Command("start")(make_message_update(text), ctx) is False


async def test_command_with_at_prefix_skips_leading_mention() -> None:
    command = await Command("start", prefix="@").parse_command("@start now", None)

    assert command == CommandObject(prefix="@", command="start", args="now")


@pytest.mark.parametrize(
    ("own_text", "forwarded_text"),
    [("note", "/ban 10"), (None, None), (None, "")],
)
async def test_command_rejects_non_command_text_or_empty_forward(
    own_text: str | None,
    forwarded_text: str | None,
) -> None:
    ctx = Ctx({})
    update = make_linked_update(MessageLinkType.FORWARD, forwarded_text)
    update.message.body.text = own_text

    assert await Command("ban")(update, ctx) is False
    assert "command" not in ctx
