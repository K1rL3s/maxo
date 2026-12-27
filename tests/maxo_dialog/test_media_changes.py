import asyncio
import os
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from maxo import Dispatcher
from maxo.bot import UploadConfig
from maxo.dialogs import Dialog, DialogManager, Window, setup_dialogs
from maxo.dialogs.api.entities import MediaAttachment, MediaId, NewMessage
from maxo.dialogs.api.protocols import MediaIdStorageProtocol
from maxo.dialogs.context.media_storage import MediaIdStorage
from maxo.dialogs.manager.message_manager import MessageManager
from maxo.dialogs.test_tools import BotClient
from maxo.dialogs.test_tools.bot_client import FakeBot
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.dialogs.widgets.media import DynamicMedia
from maxo.dialogs.widgets.text import Const
from maxo.enums import AttachmentType, ChatType
from maxo.errors import MaxBotBadRequestError
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.routing.events import MaxoUpdate
from maxo.types import (
    Callback,
    CallbackButton,
    InlineKeyboardAttachment,
    Message,
    MessageBody,
    MessageCallback,
    MessageCreated,
    PhotoAttachment,
    Recipient,
    SendMessageResult,
    UploadEndpoint,
)
from tests.constants import NOW


class Album(StatesGroup):
    view = State()


@pytest.fixture
async def bot() -> AsyncMock:
    bot = AsyncMock()
    bot.me.return_value = await FakeBot().me()
    bot.upload_config = UploadConfig(processing_max_delay=0)
    return bot


def dispatcher(
    media: list[MediaAttachment],
    storage: MediaIdStorage | None = None,
) -> Dispatcher:
    dp = Dispatcher(
        storage=JsonMemoryStorage(),
        key_builder=DefaultKeyBuilder(with_destiny=True),
    )
    window = Window(
        Const("album"),
        DynamicMedia(lambda _: media),
        state=Album.view,
        two_step_media_edit=True,
    )
    dp.include(Dialog(window))

    @dp.message_created()
    async def start(_: MessageCreated, dialog_manager: DialogManager) -> None:
        await dialog_manager.start(Album.view)

    @dp.message_callback()
    async def refresh(_: MessageCallback, dialog_manager: DialogManager) -> None:
        await dialog_manager.show()

    setup_dialogs(dp, media_id_storage=storage)
    return dp


def sent_message(chat_id: int, *tokens: str) -> Message:
    return Message(
        recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=chat_id, user_id=1),
        timestamp=NOW,
        body=MessageBody(
            mid=f"mid-{chat_id}",
            seq=1,
            text="album",
            attachments=[
                PhotoAttachment.factory(i, token, "https://cdn.test/photo")
                for i, token in enumerate(tokens)
            ],
        ),
    )


async def refresh(client: BotClient, message: Message) -> None:
    update = MessageCallback(
        timestamp=NOW,
        callback=Callback(callback_id="cb", user=client.user, timestamp=NOW),
        message=message,
    )
    await client.dp.feed_update(MaxoUpdate(update=update), client.bot)


async def test_shared_cache_does_not_change_another_chats_media(bot: AsyncMock) -> None:
    storage = MediaIdStorage()
    media = MediaAttachment(AttachmentType.IMAGE, url="https://a.test/p")
    dp = dispatcher([media], storage)
    first = BotClient(dp, chat_id=1, bot=bot)
    second = BotClient(dp, chat_id=2, bot=bot)
    original = sent_message(1, "first")
    second_id = "second"
    bot.send_message.side_effect = [
        SendMessageResult(message=original),
        SendMessageResult(message=sent_message(2, second_id)),
    ]
    bot.get_message_by_id.return_value = sent_message(1, "edited")

    await first.send("start")
    storage.cache.clear()
    await second.send("start")
    assert bot.send_message.await_count == 2
    await refresh(first, original)
    bot.edit_message.assert_not_awaited()

    original.body.text = "previous caption"
    await refresh(first, original)
    bot.edit_message.assert_awaited_once()
    assert bot.edit_message.await_args.kwargs["text"] == "album"
    (attachment,) = bot.edit_message.await_args.kwargs["attachments"]
    assert attachment.payload.token == second_id

    bot.edit_message.reset_mock()
    original.body.text = "album"
    original.body.unsafe_attachments.append(
        InlineKeyboardAttachment.factory([[CallbackButton(text="next", payload="p")]]),
    )
    await refresh(first, original)
    bot.edit_message.assert_awaited_once()
    assert len(bot.edit_message.await_args.kwargs["attachments"]) == 1


@pytest.mark.parametrize(
    ("restore_original", "error"),
    [
        (False, RuntimeError),
        (True, RuntimeError),
        (True, asyncio.CancelledError),
        (True, None),
    ],
)
async def test_album_reorder_is_retried_after_failed_edit(
    bot: AsyncMock,
    restore_original: bool,
    error: type[RuntimeError | asyncio.CancelledError] | None,
) -> None:
    media = [
        MediaAttachment(AttachmentType.IMAGE, url="https://a.test/1"),
        MediaAttachment(AttachmentType.IMAGE, url="https://a.test/2"),
    ]
    client = BotClient(dispatcher(media), bot=bot)
    original = sent_message(1, "a", "b")
    bot.send_message.return_value = SendMessageResult(message=original)
    await client.send("start")

    media.reverse()
    not_modified = MaxBotBadRequestError(
        code="400",
        error="bad_request",
        message="message is not modified",
    )
    bot.edit_message.side_effect = [
        None,
        error("failed") if error else not_modified,
        not_modified,
        None,
    ]
    if error is None:
        await refresh(client, original)
    else:
        with pytest.raises(error, match="failed"):
            await refresh(client, original)
    if restore_original:
        media.reverse()
    expected = ["a", "b"] if restore_original else ["b", "a"]
    bot.get_message_by_id.return_value = sent_message(1, *expected)
    await refresh(client, original)

    edits = [call.kwargs["attachments"] for call in bot.edit_message.await_args_list]
    assert [len(edit) for edit in edits] == [0, 2, 0, 2]
    assert [item.payload.token for item in edits[-1]] == expected


@pytest.mark.parametrize("missing_between_renders", [False, True])
async def test_same_path_with_new_mtime_uploads_again(
    bot: AsyncMock,
    tmp_path: Path,
    missing_between_renders: bool,
) -> None:
    path = tmp_path / "photo.jpg"
    path.write_bytes(b"old")
    media = MediaAttachment(AttachmentType.IMAGE, path=path)
    client = BotClient(dispatcher([media]), bot=bot)
    original = sent_message(1, "original")
    bot.send_message.return_value = SendMessageResult(message=original)
    bot.get_upload_url.return_value = UploadEndpoint(
        url="https://upload.test",
        token=path.name,
    )
    bot.get_message_by_id.return_value = sent_message(1, "replacement")
    await client.send("start")
    await refresh(client, original)
    bot.edit_message.assert_not_awaited()

    stat = path.stat()
    if missing_between_renders:
        path.unlink()
        await refresh(client, original)
        bot.edit_message.reset_mock()
    path.write_bytes(b"new")
    os.utime(path, (stat.st_atime, stat.st_mtime + 1))
    await refresh(client, original)

    assert bot.edit_message.await_count == 2
    assert bot.upload_media.await_count == 2
    assert bot.upload_media.await_args.kwargs["file"].file == b"new"


async def test_explicit_id_overrides_a_known_source(bot: AsyncMock) -> None:
    media = MediaAttachment(AttachmentType.IMAGE, url="https://a.test/p")
    client = BotClient(dispatcher([media]), bot=bot)
    original_id = "old"
    original = sent_message(1, original_id)
    bot.send_message.return_value = SendMessageResult(message=original)
    bot.get_message_by_id.return_value = sent_message(1, "new")
    await client.send("start")

    replacement = "replacement"
    media.media_id = MediaId(token=replacement)
    await refresh(client, original)

    assert bot.edit_message.await_count == 2
    (attachment,) = bot.edit_message.await_args.kwargs["attachments"]
    assert attachment.payload.token == replacement

    media.media_id = None
    await refresh(client, sent_message(1, "new"))
    (restored,) = bot.edit_message.await_args.kwargs["attachments"]
    assert restored.payload.token == original_id


async def test_file_replaced_during_send_is_uploaded_on_refresh(
    bot: AsyncMock,
    tmp_path: Path,
) -> None:
    path = tmp_path / "photo.jpg"
    path.write_bytes(b"old")
    original = sent_message(1, "original")
    client = BotClient(
        dispatcher([MediaAttachment(AttachmentType.IMAGE, path=path)]),
        bot=bot,
    )

    async def replace_after_upload(**kwargs: object) -> SendMessageResult:
        stat = path.stat()
        path.write_bytes(b"new")
        os.utime(path, (stat.st_atime, stat.st_mtime + 1))
        return SendMessageResult(message=original)

    bot.send_message.side_effect = replace_after_upload
    bot.get_upload_url.return_value = UploadEndpoint(
        url="https://upload.test",
        token=path.name,
    )
    bot.get_message_by_id.return_value = sent_message(1, "replacement")

    await client.send("start")
    await refresh(client, original)

    uploads = [call.kwargs["file"].file for call in bot.upload_media.await_args_list]
    assert uploads == [b"old", b"new"]


async def test_url_cleared_during_send_keeps_next_album_token(bot: AsyncMock) -> None:
    storage = AsyncMock(spec=MediaIdStorageProtocol)
    first = MediaAttachment(AttachmentType.IMAGE, url="https://a.test/1")
    second_url = "https://a.test/2"
    second = MediaAttachment(AttachmentType.IMAGE, url=second_url)
    second_id = "second"
    sent = sent_message(1, "first", second_id)
    message = NewMessage(recipient=sent.recipient, media=[first, second])

    async def clear_first_url(**kwargs: object) -> SendMessageResult:
        first.url = None
        return SendMessageResult(message=sent)

    bot.send_message.side_effect = clear_first_url
    await MessageManager(storage).show_message(bot, message, old_message=None)

    storage.save_media_id.assert_awaited_once_with(
        path=None,
        url=second_url,
        type=AttachmentType.IMAGE,
        media_id=MediaId(token=second_id),
    )


async def test_partial_album_response_does_not_mix_up_tokens(bot: AsyncMock) -> None:
    storage = MediaIdStorage()
    media = [
        MediaAttachment(AttachmentType.IMAGE, url="https://a.test/1"),
        MediaAttachment(AttachmentType.IMAGE, url="https://a.test/2"),
    ]
    client = BotClient(dispatcher(media, storage), bot=bot)
    bot.send_message.return_value = SendMessageResult(message=sent_message(1, "second"))
    await client.send("start")
    assert not storage.cache

    original = sent_message(1, "first", "second")
    bot.get_message_by_id.return_value = original
    await refresh(client, original)

    assert bot.edit_message.await_count == 2
    assert len(storage.cache) == 2


async def test_first_step_propagates_unexpected_bad_request(bot: AsyncMock) -> None:
    photo = MediaAttachment(AttachmentType.IMAGE, url="https://a.test/1")
    client = BotClient(dispatcher([photo]), bot=bot)
    original = sent_message(1, "first")
    bot.send_message.return_value = SendMessageResult(message=original)
    await client.send("start")

    photo.url = "https://a.test/2"
    bot.edit_message.side_effect = MaxBotBadRequestError(
        code="400",
        error="bad_request",
        message="bad attachment",
    )
    with pytest.raises(MaxBotBadRequestError, match="bad attachment"):
        await refresh(client, original)
    bot.edit_message.assert_awaited_once()
