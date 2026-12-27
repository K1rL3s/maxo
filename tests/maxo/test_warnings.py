import warnings
from unittest.mock import AsyncMock

import pytest

from maxo import Bot
from maxo.dialogs.api.entities import MediaAttachment, MediaId, NewMessage
from maxo.dialogs.manager.message_manager import MessageManager
from maxo.enums import AttachmentType, ChatType
from maxo.types import Recipient
from maxo.utils.iterators.chats import ChatsIterator  # type: ignore[deprecated]
from maxo.warnings import MaxoRuntimeWarning, MaxoWarning
from tests.constants import TOKEN

KEYBOARD_MEDIA_ID = "keyboard"


def test_ignore_maxo_warnings_keeps_application_deprecations() -> None:
    with warnings.catch_warnings(record=True, action="always") as record:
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

    with (
        warnings.catch_warnings(action="error", category=MaxoWarning),
        pytest.raises(MaxoRuntimeWarning, match="Unknown media attachment type"),
    ):
        await manager.send_message(AsyncMock(), message)
