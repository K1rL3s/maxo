import warnings
from unittest.mock import AsyncMock

import pytest

from maxo import Bot
from maxo.dialogs.api.entities import MediaAttachment, MediaId, NewMessage
from maxo.dialogs.manager.message_manager import MessageManager
from maxo.enums import AttachmentType, ChatType
from maxo.types import MessageRemoved, Recipient
from maxo.utils.iterators.chats import ChatsIterator  # type: ignore[deprecated]
from maxo.warnings import MaxoDeprecationWarning, MaxoRuntimeWarning, MaxoWarning
from tests.constants import NOW, TOKEN

KEYBOARD_MEDIA_ID = "keyboard"


async def test_deprecations_point_to_the_caller() -> None:
    bot = Bot(TOKEN, client=AsyncMock())
    update = MessageRemoved(
        timestamp=NOW,
        chat_id=1,
        message_id="mid",
        user_id=2,
    ).as_(AsyncMock())

    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always", DeprecationWarning)
        await bot.start()  # type: ignore[deprecated]
        await bot.add_members(chat_id=1, user_ids=[2])
        await bot.delete_chat(chat_id=1)
        await bot.edit_bot_info(first_name="Bot")
        await bot.get_chat_by_link(chat_link="channel")
        await bot.get_chats()
        ChatsIterator(bot)
        await update.edit_bot_info(first_name="Bot")  # type: ignore[deprecated]

    assert [(item.category, item.filename) for item in record] == [
        (MaxoDeprecationWarning, __file__),
    ] * 8


def test_ignore_maxo_warnings_keeps_application_deprecations() -> None:
    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always")
        warnings.simplefilter("ignore", MaxoWarning)
        ChatsIterator(Bot(TOKEN))
        warnings.warn("application", DeprecationWarning, stacklevel=1)

    assert [str(item.message) for item in record] == ["application"]


async def test_maxo_warning_filter_catches_unknown_dialog_media() -> None:
    manager = MessageManager(media_id_storage=AsyncMock())
    media = MediaAttachment(
        AttachmentType.INLINE_KEYBOARD,
        media_id=MediaId(token=KEYBOARD_MEDIA_ID),
    )
    message = NewMessage(
        recipient=Recipient(chat_type=ChatType.CHAT, chat_id=1),
        media=[media],
    )

    with warnings.catch_warnings():
        warnings.simplefilter("error", MaxoWarning)
        with pytest.raises(MaxoRuntimeWarning, match="Unknown media attachment type"):
            await manager.send_message(AsyncMock(), message)
