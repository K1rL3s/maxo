from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from maxo import Bot
from maxo.bot import UploadMethod
from maxo.dialogs.api.entities import (
    LinkPreviewOptions,
    MediaAttachment,
    MediaId,
    NewMessage,
    OldMessage,
    ShowMode,
)
from maxo.dialogs.api.protocols import MediaIdStorageProtocol, MessageNotModified
from maxo.dialogs.context.media_storage import MediaIdStorage
from maxo.dialogs.manager.message_manager import MessageManager
from maxo.enums import AttachmentType, ChatType
from maxo.errors import MaxBotApiError, MaxBotBadRequestError
from maxo.types import (
    Attachments,
    Callback,
    CallbackButton,
    InlineKeyboardAttachment,
    PhotoAttachment,
    Recipient,
    User,
)
from tests.conftest import message_data, only_request, response
from tests.constants import NOW

IMAGE_MEDIA_ID = "image-id"
VIDEO_MEDIA_ID = "video-id"
AUDIO_MEDIA_ID = "audio-id"
FILE_MEDIA_ID = "file-id"
KEYBOARD_MEDIA_ID = "keyboard-id"


def _make_old_message_with_kbd(mid: str = "55") -> OldMessage:
    return OldMessage(
        recipient=Recipient(chat_type=ChatType.DIALOG, user_id=1, chat_id=1),
        message_id=mid,
        sequence_id=int(mid),
        text="x",
        attachments=[InlineKeyboardAttachment.factory(buttons=[])],
    )


def _make_old_message(
    mid: str = "55",
    text: str | None = "old",
    attachments: list[Attachments] | None = None,
) -> OldMessage:
    return OldMessage(
        recipient=Recipient(chat_type=ChatType.DIALOG, user_id=1, chat_id=1),
        message_id=mid,
        sequence_id=int(mid),
        text=text,
        attachments=attachments or [],
    )


def _make_new_message(
    text: str | None = "new",
    show_mode: ShowMode = ShowMode.AUTO,
) -> NewMessage:
    return NewMessage(
        recipient=Recipient(chat_type=ChatType.DIALOG, user_id=1, chat_id=1),
        text=text,
        show_mode=show_mode,
    )


def _make_old_media_message(
    mid: str = "55",
    token: str = "old-token",  # noqa: S107
) -> OldMessage:
    return _make_old_message(
        mid=mid,
        text="old",
        attachments=[
            PhotoAttachment.factory(
                photo_id=1,
                token=token,
                url="http://e.com/old.png",
            ),
        ],
    )


def _make_new_media_message(
    show_mode: ShowMode = ShowMode.EDIT,
    two_step_media_edit: bool = True,
    media: list[MediaAttachment] | None = None,
) -> NewMessage:
    if media is None:
        media = [MediaAttachment(type=AttachmentType.IMAGE, url="http://e.com/new.png")]
    return NewMessage(
        recipient=Recipient(chat_type=ChatType.DIALOG, user_id=1, chat_id=1),
        text="new",
        show_mode=show_mode,
        two_step_media_edit=two_step_media_edit,
        media=media,
    )


def _media_with_token(
    token: str,
    media_type: AttachmentType = AttachmentType.IMAGE,
) -> MediaAttachment:
    return MediaAttachment(media_type, media_id=MediaId(token=token))


def _make_callback() -> Callback:
    return Callback(
        callback_id="cb",
        timestamp=NOW,
        user=User(
            user_id=1,
            first_name="User",
            is_bot=False,
            last_activity_time=NOW,
        ),
    )


@pytest.fixture
def manager() -> MessageManager:
    return MessageManager(MediaIdStorage())


async def test_remove_inline_kbd_skips_refetch(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"success": True})

    await manager.remove_inline_kbd(api_bot, _make_old_message_with_kbd())

    edit = only_request(make_request)
    assert (edit.method, edit.url) == ("put", "messages")
    assert edit.query == {"message_id": "55"}
    assert edit.body["attachments"] == []


async def test_remove_kbd_no_update_skips_request(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    await manager.remove_kbd(api_bot, ShowMode.NO_UPDATE, _make_old_message_with_kbd())

    make_request.assert_not_awaited()


async def test_answer_callback_ignores_invalid_query_id(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    message = "query is too old and response timeout expired or query id is invalid"
    make_request.return_value = response({"message": message}, 400)

    await manager.answer_callback(api_bot, _make_callback())

    request = only_request(make_request)
    assert request.query == {"callback_id": "cb"}
    assert request.body["notification"] == ""


async def test_answer_callback_reraises_other_api_errors(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": "boom"}, 500)

    with pytest.raises(MaxBotApiError, match="boom"):
        await manager.answer_callback(api_bot, _make_callback())


async def test_show_message_no_update_raises_not_modified(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    with pytest.raises(MessageNotModified, match="ShowMode is NO_UPDATE"):
        await manager.show_message(
            bot=api_bot,
            new_message=_make_new_message(show_mode=ShowMode.NO_UPDATE),
            old_message=None,
        )

    make_request.assert_not_awaited()


async def test_show_message_send_combines_bot_result(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": message_data("sent")})

    old = await manager.show_message(
        api_bot,
        _make_new_message(show_mode=ShowMode.SEND),
        _make_old_message(),
    )

    assert old.message_id == "m1"
    assert old.sequence_id == 1
    assert old.text == "sent"
    assert only_request(make_request).method == "post"


async def test_show_message_unchanged_returns_old_message(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    old_message = _make_old_message(text="same")

    result = await manager.show_message(api_bot, _make_new_message("same"), old_message)

    assert result is old_message
    make_request.assert_not_awaited()


async def test_show_message_delete_and_send_removes_old_message(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.side_effect = [
        response({"success": True}),
        response({"message": message_data("sent")}),
    ]

    result = await manager.show_message(
        api_bot,
        _make_new_message(show_mode=ShowMode.DELETE_AND_SEND),
        _make_old_message(),
    )

    delete, send = [call.args[0] for call in make_request.await_args_list]
    assert delete.method == "delete"
    assert delete.query == {"message_id": "55"}
    assert send.method == "post"
    assert result.message_id == "m1"


@pytest.mark.parametrize(
    "error",
    [
        "message is not modified",
        "message can't be edited",
        "message to edit not found",
        "MESSAGE_ID_INVALID",
    ],
)
async def test_remove_inline_kbd_ignores_expected_bad_request_errors(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
    error: str,
) -> None:
    make_request.return_value = response({"message": error}, 400)

    await manager.remove_inline_kbd(api_bot, _make_old_message_with_kbd())

    assert only_request(make_request).method == "put"


async def test_remove_inline_kbd_reraises_unexpected_bad_request(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": "different error"}, 400)

    with pytest.raises(MaxBotBadRequestError, match="different error"):
        await manager.remove_inline_kbd(api_bot, _make_old_message_with_kbd())


async def test_remove_message_safe_falls_back_to_remove_keyboard(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.side_effect = [
        response({"message": "message can't be deleted"}, 400),
        response({"success": True}),
    ]

    await manager.remove_message_safe(api_bot, _make_old_message_with_kbd(), None)

    delete, edit = [call.args[0] for call in make_request.await_args_list]
    assert (delete.method, edit.method) == ("delete", "put")
    assert delete.query == edit.query == {"message_id": "55"}
    assert edit.body["attachments"] == []


@pytest.mark.parametrize(
    "error",
    ["message to edit not found", "message can't be edited"],
)
async def test_edit_message_safe_sends_new_message_when_edit_fails(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
    error: str,
) -> None:
    make_request.side_effect = [
        response({"message": error}, 400),
        response({"message": message_data("sent")}),
    ]

    message = await manager.edit_message_safe(
        api_bot,
        _make_new_message(),
        _make_old_message(),
    )

    edit, send = [call.args[0] for call in make_request.await_args_list]
    assert (edit.method, send.method) == ("put", "post")
    assert edit.body["text"] == send.body["text"] == "new"
    assert message.body.mid == "m1"


@pytest.mark.parametrize("disabled", [True, False, None])
async def test_send_message_link_preview(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
    disabled: bool | None,
) -> None:
    make_request.return_value = response({"message": message_data()})
    new = _make_new_message()
    if disabled is not None:
        new.link_preview_options = LinkPreviewOptions(is_disabled=disabled, url=None)

    await manager.send_message(api_bot, new)

    query = only_request(make_request).query
    if disabled is None:
        assert "disable_link_preview" not in query
    else:
        assert query["disable_link_preview"] == str(disabled).lower()


async def test_send_media_by_id(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    media = [
        _media_with_token(IMAGE_MEDIA_ID),
        _media_with_token(VIDEO_MEDIA_ID, AttachmentType.VIDEO),
        _media_with_token(AUDIO_MEDIA_ID, AttachmentType.AUDIO),
        _media_with_token(FILE_MEDIA_ID, AttachmentType.FILE),
    ]
    make_request.return_value = response({"message": message_data()})

    await manager.send_message(api_bot, _make_new_media_message(media=media))

    attachments = only_request(make_request).body["attachments"]
    assert [(item["type"], item["payload"]["token"]) for item in attachments] == [
        ("image", IMAGE_MEDIA_ID),
        ("video", VIDEO_MEDIA_ID),
        ("audio", AUDIO_MEDIA_ID),
        ("file", FILE_MEDIA_ID),
    ]


async def test_send_file_from_path(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
    tmp_path: Path,
) -> None:
    path = tmp_path / "file.txt"
    path.write_bytes(b"file")
    api_bot.upload_config.method = UploadMethod.SINGLE
    api_bot.upload_config.processing_max_delay = 0
    make_request.side_effect = [
        response({"url": "https://upload.example/file"}),
        response({"token": FILE_MEDIA_ID}),
        response({"message": message_data()}),
    ]

    await manager.send_message(
        api_bot,
        _make_new_media_message(
            media=[MediaAttachment(AttachmentType.FILE, path=path)],
        ),
    )

    endpoint, upload, send = [call.args[0] for call in make_request.await_args_list]
    assert endpoint.query == {"type": "file"}
    assert upload.url == "https://upload.example/file"
    assert upload.file["file"][:2] == ("file.txt", b"file")
    assert send.body["attachments"] == [
        {"type": "file", "payload": {"token": FILE_MEDIA_ID}},
    ]


async def test_send_message_rejects_unsupported_url_type(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    media = MediaAttachment(AttachmentType.VIDEO, url="https://example.com/video.mp4")

    with pytest.raises(ValueError, match="URL is supported only for IMAGE"):
        await manager.send_message(api_bot, _make_new_media_message(media=[media]))

    make_request.assert_not_awaited()


async def test_unknown_media_type_is_skipped(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    media = _media_with_token(KEYBOARD_MEDIA_ID, AttachmentType.INLINE_KEYBOARD)
    make_request.return_value = response({"message": message_data()})

    with pytest.warns(RuntimeWarning, match="Unknown media attachment type"):
        await manager.send_message(api_bot, _make_new_media_message(media=[media]))

    assert only_request(make_request).body["attachments"] == []


class TestMessageChanged:
    def test_can_edit_is_always_true(self) -> None:
        manager = MessageManager(media_id_storage=AsyncMock())

        assert manager._can_edit(_make_new_message(), _make_old_message())


@pytest.mark.parametrize(
    "change",
    ["text", "keyboard", "link_preview", "add_media", "keep_media", "remove_media"],
)
async def test_show_message_edits_changed_content(
    manager: MessageManager,
    change: str,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    old = (
        _make_old_media_message()
        if change in {"keep_media", "remove_media"}
        else _make_old_message()
    )
    new = _make_new_message("old")
    if change == "text":
        new.text = "new"
    elif change == "keyboard":
        new.keyboard = [[CallbackButton(text="b", payload="p")]]
    elif change == "link_preview":
        new.link_preview_options = LinkPreviewOptions(is_disabled=True, url=None)
    elif change in {"add_media", "keep_media"}:
        new.media = [_media_with_token("old-token")]
    make_request.side_effect = [
        response({"success": True}),
        response(message_data("edited")),
    ]

    result = await manager.show_message(api_bot, new, old)

    edit, read = [call.args[0] for call in make_request.await_args_list]
    assert edit.url == "messages"
    assert edit.query["message_id"] == old.message_id
    assert edit.body["text"] == new.text
    assert read.url == f"messages/{old.message_id}"
    assert result.text == "edited"


async def test_remove_kbd_delete_and_send(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"success": True})
    await manager.remove_kbd(api_bot, ShowMode.DELETE_AND_SEND, None)
    make_request.assert_not_awaited()

    await manager.remove_kbd(api_bot, ShowMode.DELETE_AND_SEND, _make_old_message())

    delete = only_request(make_request)
    assert delete.method == "delete"
    assert delete.query == {"message_id": "55"}


async def test_remove_message_safe_ignores_missing_message(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response(
        {"message": "message to delete not found"},
        400,
    )

    await manager.remove_message_safe(api_bot, _make_old_message(), None)

    assert only_request(make_request).method == "delete"


async def test_remove_message_safe_reraises_unknown_error(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": "boom"}, 400)

    with pytest.raises(MaxBotBadRequestError, match="boom"):
        await manager.remove_message_safe(api_bot, _make_old_message(), None)


async def test_edit_message_safe_maps_not_modified(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": "message is not modified"}, 400)

    with pytest.raises(MessageNotModified) as exc_info:
        await manager.edit_message_safe(
            api_bot,
            _make_new_message(),
            _make_old_message(),
        )

    assert isinstance(exc_info.value.__cause__, MaxBotBadRequestError)


async def test_edit_message_safe_reraises_unknown_error(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.return_value = response({"message": "boom"}, 400)

    with pytest.raises(MaxBotBadRequestError, match="boom"):
        await manager.edit_message_safe(
            api_bot,
            _make_new_message(),
            _make_old_message(),
        )


async def test_edit_message_refetches_result(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    make_request.side_effect = [
        response({"success": True}),
        response(message_data("edited")),
    ]

    result = await manager.edit_message(
        api_bot,
        _make_new_message(),
        _make_old_message(),
    )

    edit, read = [call.args[0] for call in make_request.await_args_list]
    assert (edit.method, read.method) == ("put", "get")
    assert read.url == "messages/55"
    assert result.body.text == "edited"
    assert result.bot is api_bot


@pytest.mark.parametrize("show_mode", [ShowMode.EDIT, ShowMode.AUTO])
async def test_two_step_media_edit(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
    show_mode: ShowMode,
) -> None:
    new = _make_new_media_message(show_mode=show_mode)
    old = _make_old_media_message()
    new.text = "old"
    make_request.side_effect = [
        response({"success": True}),
        response({"success": True}),
        response(message_data("edited")),
    ]

    await manager.show_message(api_bot, new, old)

    clear, edit, read = [call.args[0] for call in make_request.await_args_list]
    assert clear.query["message_id"] == edit.query["message_id"] == old.message_id
    assert clear.body["attachments"] == []
    (image,) = edit.body["attachments"]
    assert image["type"] == "image"
    assert image["payload"]["url"] == "http://e.com/new.png"
    assert read.url == f"messages/{old.message_id}"


@pytest.mark.parametrize(
    ("new_message", "old_message"),
    [
        (_make_new_media_message(two_step_media_edit=False), _make_old_media_message()),
        (_make_new_media_message(), _make_old_message()),
        (_make_new_media_message(media=[]), _make_old_media_message()),
    ],
)
async def test_single_step_media_edit(
    manager: MessageManager,
    api_bot: Bot,
    make_request: AsyncMock,
    new_message: NewMessage,
    old_message: OldMessage,
) -> None:
    make_request.side_effect = [
        response({"success": True}),
        response(message_data("edited")),
    ]

    await manager.edit_message(api_bot, new_message, old_message)

    edit, read = [call.args[0] for call in make_request.await_args_list]
    assert edit.query["message_id"] == old_message.message_id
    assert bool(edit.body["attachments"]) == bool(new_message.media)
    assert read.url == f"messages/{old_message.message_id}"


def sent_album(*tokens: str) -> dict[str, object]:
    message = message_data("new")
    message["body"] = {
        "mid": "1",
        "seq": 1,
        "text": "new",
        "attachments": [
            {
                "type": "image",
                "payload": {"photo_id": i, "token": token, "url": f"https://e.com/{i}"},
            }
            for i, token in enumerate(tokens, start=1)
        ],
    }
    return {"message": message}


async def test_does_not_cache_explicit_media_id(
    api_bot: Bot,
    make_request: AsyncMock,
) -> None:
    storage = AsyncMock(spec=MediaIdStorageProtocol)
    manager = MessageManager(storage)
    new = _make_new_media_message(media=[_media_with_token("explicit")])
    make_request.return_value = response(sent_album("server-token"))

    await manager.send_message(api_bot, new)

    storage.save_media_id.assert_not_awaited()


async def test_mixed_album_preserves_order_and_caches_server_ids(
    api_bot: Bot,
    make_request: AsyncMock,
    tmp_path: Path,
) -> None:
    path = tmp_path / "pic.png"
    path.write_bytes(b"photo")
    api_bot.upload_config.method = UploadMethod.SINGLE
    url = "https://example.com/image.png"
    media = [
        _media_with_token("explicit"),
        MediaAttachment(AttachmentType.IMAGE, path=path),
        MediaAttachment(AttachmentType.IMAGE, url=url),
    ]
    storage = MediaIdStorage()
    manager = MessageManager(storage)
    make_request.side_effect = [
        response({"url": "https://upload.example/image"}),
        response({"token": "upload-token"}),
        response(sent_album("explicit-token", "path-token", "url-token")),
    ]

    await manager.send_message(api_bot, _make_new_media_message(media=media))

    endpoint, upload, send = [call.args[0] for call in make_request.await_args_list]
    assert endpoint.query == {"type": "image"}
    assert upload.file["file"][:2] == ("pic.png", b"photo")
    explicit, uploaded, linked = send.body["attachments"]
    assert [explicit["payload"]["token"], uploaded["payload"]["token"]] == [
        "explicit",
        "upload-token",
    ]
    assert linked["payload"]["url"] == url
    path_id = await storage.get_media_id(path, None, AttachmentType.IMAGE)
    url_id = await storage.get_media_id(None, url, AttachmentType.IMAGE)
    assert path_id is not None
    assert url_id is not None
    assert [path_id.token, url_id.token] == ["path-token", "url-token"]
