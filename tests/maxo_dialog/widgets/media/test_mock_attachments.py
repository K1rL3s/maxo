from pathlib import Path

from maxo.dialogs import DialogManager
from maxo.dialogs.api.entities import MediaAttachment, MediaId, NewMessage
from maxo.dialogs.test_tools import MockMessageManager
from maxo.dialogs.test_tools.bot_client import FakeBot
from maxo.dialogs.widgets.media import DynamicMedia, StaticMedia
from maxo.enums import AttachmentType, ChatType
from maxo.types import CallbackButton, InlineKeyboardAttachment, Recipient


async def test_mock_message_keeps_media_and_keyboard(
    mock_manager: DialogManager,
    message_manager: MockMessageManager,
) -> None:
    album = (
        StaticMedia(url="https://example.org/photo.png")
        + DynamicMedia("selection")
        + StaticMedia(type=AttachmentType.FILE, path=Path("missing/report.pdf"))
    )
    video_id = "video"
    audio_id = "audio"
    selection = [
        MediaAttachment(AttachmentType.VIDEO, media_id=MediaId(token=video_id)),
        MediaAttachment(AttachmentType.AUDIO, file_id=MediaId(token=audio_id)),
    ]
    message = NewMessage(
        recipient=Recipient(chat_type=ChatType.CHAT, chat_id=1),
        media=await album.render_media({"selection": selection}, mock_manager),
        keyboard=[[CallbackButton(text="Next", payload="next")]],
    )

    sent = await message_manager.show_message(FakeBot(), message, None)

    body = message_manager.one_message().body
    assert body.photo[0].payload.url == "https://example.org/photo.png"
    assert body.video[0].payload.token == video_id
    assert body.audio is not None
    assert body.audio.payload.token == audio_id
    assert body.file is not None
    assert body.file.filename == "report.pdf"
    assert body.file.payload.token
    assert sent.media == [body.photo[0], body.video[0], body.audio, body.file]
    assert isinstance(body.unsafe_attachments[-1], InlineKeyboardAttachment)
    assert sent.keyboard == message.keyboard
