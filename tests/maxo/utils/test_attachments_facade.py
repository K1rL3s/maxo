from collections.abc import Iterator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiohttp import ClientSession
from unihttp.http import HTTPRequest, HTTPResponse

from maxo import Bot
from maxo.bot import UploadMethod
from maxo.enums import UploadType
from maxo.serialization import get_retort
from maxo.types import (
    AudioAttachmentRequest,
    CallbackButton,
    FileAttachmentRequest,
    InlineKeyboardAttachmentRequest,
    Message,
    PhotoAttachmentRequest,
    VideoAttachmentRequest,
)
from maxo.utils.upload_media import BufferedInputFile
from tests.conftest import message_data, response

UPLOAD_URL = "https://upload.example/file"


@pytest.fixture(autouse=True)
def file_post() -> Iterator[MagicMock]:
    with patch.object(ClientSession, "post") as post:
        result = post.return_value.__aenter__.return_value
        result.status = 200
        result.read.return_value = b'{"token": "resumable-token"}'
        yield post


@pytest.fixture
def message(api_bot: Bot, make_request: AsyncMock) -> Message:
    async def upload(request: HTTPRequest) -> HTTPResponse[object]:
        if request.url == "uploads":
            return response({"url": UPLOAD_URL})
        assert request.url == UPLOAD_URL
        assert "Authorization" not in request.header
        filename, data, _ = request.file["file"]
        return response({"token": f"{filename}-{data[:8].decode()}"})

    make_request.side_effect = upload
    return get_retort().load(message_data(), Message).as_(api_bot)


async def test_build_media_only_input_files(message: Message) -> None:
    with patch("asyncio.sleep") as sleep:
        result = await message.build_attachments(
            base=[],
            files=[
                BufferedInputFile.image(b"photo", "photo.jpg"),
                BufferedInputFile.video(b"video", "video.mp4"),
            ],
        )

    sleep.assert_not_awaited()
    assert result == [
        PhotoAttachmentRequest.factory(token="photo.jpg-photo"),  # noqa: S106
        VideoAttachmentRequest.factory("video.mp4-video"),
    ]


async def test_build_media_waits_for_file_type(message: Message) -> None:
    message.bot.upload_config.processing_base_delay = 0.25
    message.bot.upload_config.processing_delay_per_mib = 0.5
    with patch("asyncio.sleep") as sleep:
        result = await message.build_attachments(
            base=[],
            files=[BufferedInputFile.file(b"x" * (2 * 1024 * 1024), "big.bin")],
        )

    sleep.assert_awaited_once_with(1.25)
    assert isinstance(result[0], FileAttachmentRequest)


async def test_build_media_only_requests(
    message: Message,
    make_request: AsyncMock,
) -> None:
    media: list[PhotoAttachmentRequest | VideoAttachmentRequest] = [
        PhotoAttachmentRequest.factory(token="photo"),  # noqa: S106
        VideoAttachmentRequest.factory("video"),
    ]

    assert await message.build_attachments(base=[], files=media) == media
    make_request.assert_not_awaited()


async def test_build_media_mixed_order(message: Message) -> None:
    first = VideoAttachmentRequest.factory("video1")
    second = VideoAttachmentRequest.factory("video2")
    result = await message.build_attachments(
        base=[],
        files=[
            BufferedInputFile.image(b"one", "a.jpg"),
            first,
            BufferedInputFile.image(b"two", "b.jpg"),
            second,
        ],
    )

    assert result == [
        PhotoAttachmentRequest.factory(token="a.jpg-one"),  # noqa: S106
        first,
        PhotoAttachmentRequest.factory(token="b.jpg-two"),  # noqa: S106
        second,
    ]


async def test_build_attachments_no_files(
    message: Message,
    make_request: AsyncMock,
) -> None:
    assert await message.build_attachments(base=[], files=None, keyboard=None) == []
    make_request.assert_not_awaited()


async def test_build_attachments_with_keyboard(message: Message) -> None:
    button = CallbackButton(text="open", payload="payload")

    (attachment,) = await message.build_attachments(base=[], keyboard=((button,),))

    assert isinstance(attachment, InlineKeyboardAttachmentRequest)
    assert attachment.payload.buttons == [[button]]


async def test_send_media_uploads_file_before_sending(
    message: Message,
    make_request: AsyncMock,
) -> None:
    make_request.side_effect = [
        response({"url": UPLOAD_URL}),
        response({"token": "image-token"}),
        response({"message": message_data("sent")}),
    ]

    sent = await message.send_media(BufferedInputFile.image(b"photo", "photo.jpg"))

    endpoint, upload, send = [call.args[0] for call in make_request.await_args_list]
    assert endpoint.url == "uploads"
    assert endpoint.query == {"type": "image"}
    assert upload.url == UPLOAD_URL
    assert upload.file["file"][:2] == ("photo.jpg", b"photo")
    assert "Authorization" not in upload.header
    assert send.url == "messages"
    assert send.body["attachments"] == [
        {"type": "image", "payload": {"token": "image-token"}},
    ]
    assert sent.body.text == "sent"
    assert sent.bot is message.bot


async def test_build_media_attachments_for_all_known_upload_types(
    message: Message,
) -> None:
    files = [
        BufferedInputFile.file(b"file", "file.bin"),
        BufferedInputFile.audio(b"audio", "audio.mp3"),
        BufferedInputFile.video(b"video", "video.mp4"),
        BufferedInputFile.image(b"image", "image.png"),
    ]

    result = await message.build_media_attachments(files)

    assert result == [
        FileAttachmentRequest.factory("file.bin-file"),
        AudioAttachmentRequest.factory("audio.mp3-audio"),
        VideoAttachmentRequest.factory("video.mp4-video"),
        PhotoAttachmentRequest.factory(token="image.png-image"),  # noqa: S106
    ]


async def test_build_media_attachments_skips_unknown_upload_type(
    message: Message,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with patch.object(Message, "upload_media", return_value=("unknown", "token")):
        result = await message.build_media_attachments(
            [BufferedInputFile.file(b"file", "file.bin")],
        )

    assert result == []
    assert "unknown attachment type" in caplog.text


async def test_upload_media_uses_resumable_when_configured(
    message: Message,
    make_request: AsyncMock,
    file_post: MagicMock,
) -> None:
    message.bot.upload_config.method = UploadMethod.RESUMABLE
    make_request.side_effect = [
        response({"url": UPLOAD_URL, "token": "endpoint-token"}),
    ]

    result = await message.upload_media(BufferedInputFile.image(b"image", "image.png"))

    assert result == (UploadType.IMAGE, "endpoint-token")
    file_post.assert_called_once()
    assert file_post.call_args.kwargs["data"] == b"image"
    assert file_post.call_args.kwargs["headers"]["Content-Range"] == "bytes 0-4/5"


async def test_upload_media_uses_single_when_configured(
    message: Message,
    file_post: MagicMock,
) -> None:
    message.bot.upload_config.method = UploadMethod.SINGLE
    message.bot.upload_config.resumable_threshold = 1

    result = await message.upload_media(BufferedInputFile.video(b"video", "video.mp4"))

    assert result == (UploadType.VIDEO, "video.mp4-video")
    file_post.assert_not_called()


async def test_upload_media_single_retval_falls_back_to_endpoint_token(
    message: Message,
    make_request: AsyncMock,
) -> None:
    message.bot.upload_config.method = UploadMethod.SINGLE
    make_request.side_effect = [
        response({"url": UPLOAD_URL, "token": "endpoint-token"}),
        response(b"<retval>1</retval>"),
    ]

    result = await message.upload_media(BufferedInputFile.video(b"video", "video.mp4"))

    assert result == (UploadType.VIDEO, "endpoint-token")
    assert make_request.await_count == 2


@pytest.mark.parametrize(
    ("data", "expected"),
    [(b"abc", "f.bin-abc"), (b"abcd", "resumable-token")],
)
async def test_upload_media_auto_uses_threshold(
    message: Message,
    data: bytes,
    expected: str,
) -> None:
    message.bot.upload_config.resumable_threshold = 4

    result = await message.upload_media(BufferedInputFile.file(data, "f.bin"))

    assert result == (UploadType.FILE, expected)


async def test_upload_media_raises_without_any_token(
    message: Message,
    file_post: MagicMock,
) -> None:
    message.bot.upload_config.method = UploadMethod.RESUMABLE
    file_post.return_value.__aenter__.return_value.read.return_value = b"0-4/5"

    with pytest.raises(RuntimeError, match="Could not get upload token"):
        await message.upload_media(BufferedInputFile.audio(b"audio", "audio.mp3"))


@pytest.mark.parametrize("method", list(UploadMethod))
async def test_upload_media_empty_file_rejected(
    message: Message,
    make_request: AsyncMock,
    file_post: MagicMock,
    method: UploadMethod,
) -> None:
    message.bot.upload_config.method = method

    with pytest.raises(ValueError, match="пустой файл"):
        await message.upload_media(BufferedInputFile.file(b"", "empty.bin"))

    make_request.assert_not_awaited()
    file_post.assert_not_called()
