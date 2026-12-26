from multiprocessing import get_context
from typing import TYPE_CHECKING

import pytest

import maxo as api
from maxo.serialization import get_retort
from maxo.types import FacadeMaxoType
from tests.constants import NOW, TOKEN

if TYPE_CHECKING:
    import maxo
    from maxo import types
    from maxo.types import MessageRemoved


class Bot(FacadeMaxoType):
    name: str


class Batch(FacadeMaxoType):
    author: "Bot"
    updates: "list[types.MessageCreated | MessageRemoved]"


def _bind_in_fresh_process(warm: bool) -> None:
    if warm:
        get_retort()

    bot = api.Bot(TOKEN)
    assert Bot(name="A").as_(bot).bot is bot
    assert "MessageRemoved" not in globals()

    update = api.types.MessageRemoved(
        timestamp=NOW,
        chat_id=1,
        user_id=2,
        message_id="m",
    )
    batch = Batch(author=Bot(name="B"), updates=[update]).as_(bot)

    assert batch.author.bot is bot
    assert update.bot is bot
    assert not {"maxo", "types", "MessageRemoved"}.intersection(globals())


@pytest.mark.parametrize("warm", [False, True], ids=["cold", "after_retort"])
def test_binding_skips_application_type_checking(warm: bool) -> None:
    process = get_context("spawn").Process(target=_bind_in_fresh_process, args=(warm,))
    process.start()
    process.join()
    assert process.exitcode == 0


class Envelope(FacadeMaxoType):
    type Author = Bot

    author: "Author"


class Notification(Envelope):
    update: "maxo.types.MessageRemoved | None" = None


def test_binding_preserves_inherited_alias_with_type_only_update() -> None:
    bot = api.Bot(TOKEN)
    notice = Notification(author=Bot(name="B")).as_(bot)

    assert notice.author.bot is bot
