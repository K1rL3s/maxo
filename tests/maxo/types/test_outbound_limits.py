from unittest.mock import AsyncMock

import pytest

from maxo.bot.upload import UploadConfig
from maxo.enums import AttachmentRequestType, ButtonType, ChatType, UploadType
from maxo.types import (
    AudioAttachment,
    BotAddedToChat,
    CommentMessage,
    CommentMessageBody,
    FileAttachmentRequest,
    InlineKeyboardAttachmentRequest,
    LinkButton,
    MessageButton,
    MessageCallback,
    NewMessageBody,
    PhotoAttachmentRequest,
    Recipient,
    UploadEndpoint,
)
from maxo.types.buttons import InlineButtons
from maxo.utils.builders import AttachmentRequestBuilder
from maxo.utils.upload_media import BufferedInputFile
from tests.constants import NOW

from .conftest import make_callback, make_message


async def test_message_limits_before_upload_and_clear_edit() -> None:
    bot = AsyncMock()
    message = make_message().as_(bot)
    text = "я" * 4000
    await message.send_message(text)
    assert bot.send_message.await_args.kwargs["text"] == text

    media = [BufferedInputFile.image(b"photo", "photo.jpg")]
    with pytest.raises(ValueError, match="4000"):
        await message.answer(text + "я", media=media)
    with pytest.raises(ValueError, match="4000"):
        await message.edit_message(text + "я", media=media)
    bot.get_upload_url.assert_not_called()
    bot.send_message.assert_awaited_once()
    bot.edit_message.assert_not_called()

    await message.edit_message(text="", attachments=[])
    assert bot.edit_message.await_args.kwargs["text"] == ""
    assert bot.edit_message.await_args.kwargs["attachments"] == []


async def test_chat_and_comment_shortcuts_reject_long_text() -> None:
    bot = AsyncMock()
    chat = BotAddedToChat(timestamp=NOW, chat_id=1, is_channel=False).as_(bot)
    comment = CommentMessage(
        body=CommentMessageBody(mid="comment", seq=1, text="old"),
        recipient=Recipient(chat_type=ChatType.CHANNEL, chat_id=1, post_id="post"),
        timestamp=NOW,
    ).as_(bot)
    for send in (chat.send_message, comment.send_comment, comment.edit_comment):
        with pytest.raises(ValueError, match="4000"):
            await send(text="я" * 4001)
    assert not bot.mock_calls


async def test_keyboard_preflight_in_facades_and_callback_body() -> None:
    bot = AsyncMock()
    message = make_message().as_(bot)
    keyboard: list[list[InlineButtons]] = [
        [LinkButton(text="Сайт", url="https://example.org")] * 4,
    ]
    request = InlineKeyboardAttachmentRequest.factory(buttons=keyboard)
    with pytest.raises(ValueError, match="max width: 3"):
        await message.send_message(keyboard=keyboard)
    with pytest.raises(ValueError, match="max width: 3"):
        await message.edit_message(attachments=[request])
    update = MessageCallback(callback=make_callback(), timestamp=NOW).as_(bot)
    with pytest.raises(ValueError, match="max width: 3"):
        await update.callback_answer(message=NewMessageBody(attachments=[request]))
    with pytest.raises(ValueError, match="4000"):
        await update.callback_answer(message=NewMessageBody(text="я" * 4001))
    assert not bot.mock_calls


async def test_attachments_count_includes_keyboard_and_new_media() -> None:
    bot = AsyncMock()
    message = make_message().as_(bot)
    photos = [PhotoAttachmentRequest.factory(url="https://example.org/p")] * 11
    keyboard = [[MessageButton(text="Да")]]
    attachments = await message.build_attachments(photos, keyboard)
    assert len(attachments) == 12
    with pytest.raises(ValueError, match="12"):
        await message.build_attachments(
            photos,
            keyboard,
            files=[BufferedInputFile.video(b"video", "clip.mp4")],
        )
    bot.get_upload_url.assert_not_called()


async def test_file_can_accompany_only_keyboard() -> None:
    message = make_message()
    keyboard = [[MessageButton(text="Да")]]
    document = FileAttachmentRequest.factory("doc")
    attachments = await message.build_attachments([document], keyboard)
    assert attachments[0] is document
    assert isinstance(attachments[1], InlineKeyboardAttachmentRequest)
    with pytest.raises(ValueError, match="file"):
        await message.build_attachments(
            [PhotoAttachmentRequest.factory(url="https://example.org/p")],
            files=[BufferedInputFile.file(b"doc", "notes.txt")],
        )


def test_attachment_builder_checks_combinations() -> None:
    keyboard = [[MessageButton(text="Да")]]
    builder = AttachmentRequestBuilder().add_contact(contact_id=1)
    assert len(builder.add_inline_keyboard(keyboard).build()) == 2
    with pytest.raises(ValueError, match="contact"):
        builder.add_video("video").build()
    builder = AttachmentRequestBuilder().add_inline_keyboard(keyboard)
    with pytest.raises(ValueError, match="sticker"):
        builder.add_sticker("hi").build()
    builder = AttachmentRequestBuilder().add_inline_keyboard(keyboard)
    with pytest.raises(ValueError, match="inline_keyboard"):
        builder.add_inline_keyboard(keyboard).build()


@pytest.mark.parametrize(
    ("kind", "limit"),
    [
        (UploadType.IMAGE, 50 * 1024**2),
        (UploadType.VIDEO, 250 * 1024**2),
        (UploadType.AUDIO, 256 * 1024**2),
        (UploadType.FILE, 4 * 1024**3),
    ],
)
async def test_upload_size_limit(kind: UploadType, limit: int) -> None:
    bot = AsyncMock()
    message = make_message().as_(bot)
    file = BufferedInputFile(b"data", "я" * 200, kind)
    with pytest.raises(ValueError, match=str(limit)):
        await message.upload_media(file, size=limit + 1)
    bot.get_upload_url.assert_not_called()

    bot.upload_config = UploadConfig()
    bot.get_upload_url.return_value = UploadEndpoint(
        url="https://example.org/upload",
        token=kind.value,
    )
    await message.upload_media(file, size=limit)
    bot.get_upload_url.assert_awaited_once_with(type=kind)


async def test_validate_all_sizes_before_first_upload() -> None:
    bot = AsyncMock()
    message = make_message().as_(bot)
    image = BufferedInputFile.image(b"photo", "image.jpg")
    with pytest.raises(ValueError, match="image"):
        await message.build_media_attachments([image, image], sizes=[10, 100_000_000])
    bot.get_upload_url.assert_not_called()


async def test_upload_file_name_limit_before_any_upload() -> None:
    bot = AsyncMock()
    message = make_message().as_(bot)
    name = "я" * 196 + ".jpg"
    valid = BufferedInputFile.image(b"photo", name)
    invalid = BufferedInputFile.image(b"photo", "я" + name)

    with pytest.raises(ValueError, match="200"):
        await message.build_media_attachments([valid, invalid])
    with pytest.raises(ValueError, match="200"):
        await message.upload_media(invalid)
    bot.get_upload_url.assert_not_called()


async def test_preflight_uses_the_button_and_attachment_types_sent_to_max() -> None:
    message = make_message()
    link = LinkButton(text="Сайт", url="https://example.org", type=ButtonType.MESSAGE)
    with pytest.raises(ValueError, match="max width: 3"):
        await message.build_attachments([], keyboard=[[link] * 4])

    document = FileAttachmentRequest.factory("doc")
    document.type = AttachmentRequestType.IMAGE
    with pytest.raises(ValueError, match="file"):
        await message.build_attachments([document, document])


async def test_audio_must_be_sent_alone_before_upload() -> None:
    bot = AsyncMock()
    bot.get_upload_url.side_effect = AssertionError
    message = make_message().as_(bot)
    keyboard = [[MessageButton(text="Да")]]
    with pytest.raises(ValueError, match="audio"):
        await message.send_media(
            BufferedInputFile.audio(b"audio", "song.mp3"),
            keyboard=keyboard,
        )

    audio = AudioAttachment.factory("https://example.org/song.mp3", "song")
    update = MessageCallback(callback=make_callback(), timestamp=NOW).as_(bot)
    with pytest.raises(ValueError, match="audio"):
        await update.callback_answer(message=NewMessageBody(attachments=[audio, audio]))
    assert not bot.mock_calls

    builder = AttachmentRequestBuilder().add_audio("song")
    assert builder.build() == [audio.to_request()]
    with pytest.raises(ValueError, match="audio"):
        builder.add_video("video").build()


async def test_empty_keyboard_attachment_is_rejected_before_upload() -> None:
    bot = AsyncMock()
    bot.get_upload_url.side_effect = AssertionError
    message = make_message().as_(bot)
    photo = BufferedInputFile.image(b"photo", "p.jpg")
    with pytest.raises(ValueError, match="ряд"):
        await message.send_media(photo, keyboard=[])
    with pytest.raises(ValueError, match="ряд"):
        AttachmentRequestBuilder().add_inline_keyboard([])
    assert not bot.mock_calls
