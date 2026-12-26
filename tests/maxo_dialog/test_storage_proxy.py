from datetime import UTC, datetime

import pytest

from maxo.dialogs.api.entities import DEFAULT_STACK_ID, AccessSettings, Stack
from maxo.dialogs.api.exceptions import UnknownIntent, UnknownState
from maxo.dialogs.context.storage import StorageProxy
from maxo.dialogs.test_tools.bot_client import FakeBot
from maxo.dialogs.test_tools.memory_storage import JsonMemoryStorage
from maxo.enums import ChatType
from maxo.fsm import State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.fsm.storages.memory import SimpleEventIsolation
from maxo.types import (
    Attachments,
    AudioAttachment,
    CallbackButton,
    ContactAttachment,
    FileAttachment,
    InlineKeyboardAttachment,
    LocationAttachment,
    PhotoAttachment,
    ShareAttachment,
    StickerAttachment,
    User,
    VideoAttachment,
)


async def test_save_load_stack_with_all_attachments() -> None:
    bot = FakeBot()
    chat_id = 123
    user_id = 456
    key_builder = DefaultKeyBuilder(with_destiny=True)
    storage = JsonMemoryStorage()

    storage_proxy = StorageProxy(
        storage=storage,
        events_isolation=SimpleEventIsolation(key_builder=key_builder),
        user_id=user_id,
        chat_id=chat_id,
        chat_type=ChatType.DIALOG,
        bot=bot,
        state_groups={},
    )

    last_attachments: list[Attachments] = [
        PhotoAttachment.factory(
            photo_id=1,
            token="photo_token",  # noqa: S106
            url="https://example.com/photo.jpg",
        ),
        VideoAttachment.factory(
            url="https://example.com/video.mp4",
            token="video_token",  # noqa: S106
        ),
        AudioAttachment.factory(
            url="https://example.com/audio.mp3",
            token="audio_token",  # noqa: S106
        ),
        FileAttachment.factory(
            url="https://example.com/file.txt",
            token="file_token",  # noqa: S106
            filename="file.txt",
            size=123,
        ),
        StickerAttachment.factory(
            url="https://example.com/sticker.webp",
            code="sticker_code",
            width=128,
            height=128,
        ),
        ContactAttachment.factory(),
        InlineKeyboardAttachment.factory(
            buttons=[[CallbackButton(text="test", payload="test_payload")]],
        ),
        ShareAttachment.factory(
            url="https://example.com",
            token="share_token",  # noqa: S106
        ),
        LocationAttachment(latitude=55.7558, longitude=37.6173),
    ]
    original_stack = Stack(
        _id="test_stack",
        intents=["a", "b"],
        last_message_id="12345",
        last_sequence_id=1,
        last_attachments=last_attachments,
    )

    await storage_proxy.save_stack(original_stack)
    loaded_stack = await storage_proxy.load_stack("test_stack")

    assert loaded_stack is not None
    assert loaded_stack.id == original_stack.id
    assert loaded_stack.intents == original_stack.intents
    assert loaded_stack.last_message_id == original_stack.last_message_id
    assert loaded_stack.last_sequence_id == original_stack.last_sequence_id
    assert loaded_stack.last_attachments == original_stack.last_attachments

    assert len(loaded_stack.last_attachments) == 9
    assert isinstance(loaded_stack.last_attachments[0], PhotoAttachment)
    assert isinstance(loaded_stack.last_attachments[1], VideoAttachment)
    assert isinstance(loaded_stack.last_attachments[2], AudioAttachment)
    assert isinstance(loaded_stack.last_attachments[3], FileAttachment)
    assert isinstance(loaded_stack.last_attachments[4], StickerAttachment)
    assert isinstance(loaded_stack.last_attachments[5], ContactAttachment)
    assert isinstance(loaded_stack.last_attachments[6], InlineKeyboardAttachment)
    assert isinstance(loaded_stack.last_attachments[7], ShareAttachment)
    assert isinstance(loaded_stack.last_attachments[8], LocationAttachment)

    assert loaded_stack.last_attachments[0].payload.token == "photo_token"  # noqa: S105
    assert loaded_stack.last_attachments[1].payload.token == "video_token"  # noqa: S105
    assert loaded_stack.last_attachments[2].payload.token == "audio_token"  # noqa: S105
    assert loaded_stack.last_attachments[3].payload.token == "file_token"  # noqa: S105
    assert loaded_stack.last_attachments[4].payload.code == "sticker_code"
    button = loaded_stack.last_attachments[6].payload.buttons[0][0]
    assert isinstance(button, CallbackButton)
    assert button.payload == "test_payload"
    assert loaded_stack.last_attachments[7].payload.token == "share_token"  # noqa: S105
    assert loaded_stack.last_attachments[8].latitude == 55.7558


def make_proxy(storage: JsonMemoryStorage | None = None) -> StorageProxy:
    return StorageProxy(
        storage=storage or JsonMemoryStorage(),
        events_isolation=SimpleEventIsolation(
            key_builder=DefaultKeyBuilder(with_destiny=True),
        ),
        user_id=456,
        chat_id=123,
        chat_type=ChatType.DIALOG,
        bot=FakeBot(),
        state_groups={"SG": SG},
    )


class SG(StatesGroup):
    first = State()


async def test_remove_context_clears_data() -> None:
    proxy = make_proxy()
    stack = Stack()
    context = stack.push(SG.first, {})
    await proxy.save_context(context)

    await proxy.remove_context(context.id)

    with pytest.raises(UnknownIntent):
        await proxy.load_context(context.id)


async def test_remove_stack_clears_data() -> None:
    proxy = make_proxy()
    stack = Stack()
    stack.push(SG.first, {})
    await proxy.save_stack(stack)

    await proxy.remove_stack(stack.id)

    assert (await proxy.load_stack(stack.id)).empty()


async def test_save_stack_ignores_none() -> None:
    await make_proxy().save_stack(None)


async def test_save_context_ignores_none() -> None:
    await make_proxy().save_context(None)


@pytest.mark.parametrize(
    ("state", "error"),
    [
        (State("first", group_name="Missing"), "Unknown state group Missing"),
        (State("missing", group_name="SG"), "Unknown state SG:missing"),
    ],
)
async def test_load_context_rejects_unknown_state(state: State, error: str) -> None:
    proxy = make_proxy()
    context = Stack().push(state, {})
    await proxy.save_context(context)

    with pytest.raises(UnknownState, match=error):
        await proxy.load_context(context.id)


@pytest.mark.parametrize("settings", [None, AccessSettings(user_ids=[1], custom="c")])
async def test_save_load_context_keeps_state_and_access_settings(
    settings: AccessSettings | None,
) -> None:
    proxy = make_proxy()
    context = Stack().push(SG.first, {})
    context.access_settings = settings

    await proxy.save_context(context)
    loaded = await proxy.load_context(context.id)

    assert loaded.state is SG.first
    assert loaded.access_settings == settings


async def test_load_access_settings_without_user_ids() -> None:
    storage = JsonMemoryStorage()
    proxy = make_proxy(storage)
    context = Stack().push(SG.first, {})
    await proxy.save_context(context)
    (key,) = storage.storage
    data = await storage.get_data(key)
    data["access_settings"] = {"custom": "x"}
    await storage.set_data(key, data)

    loaded = await proxy.load_context(context.id)

    assert loaded.access_settings == AccessSettings(user_ids=[], custom="x")


async def test_save_load_stack_keeps_access_settings() -> None:
    proxy = make_proxy()
    stack = Stack(_id="restricted", access_settings=AccessSettings(user_ids=[1]))
    stack.push(SG.first, {})

    await proxy.save_stack(stack)
    loaded = await proxy.load_stack("restricted")

    assert loaded.access_settings is not None
    assert loaded.access_settings.user_ids == [1]


async def test_load_stack_without_access_settings_uses_default() -> None:
    storage = JsonMemoryStorage()
    proxy = make_proxy(storage)
    await proxy.save_stack(Stack(_id=DEFAULT_STACK_ID, intents=["a"]))
    (key,) = storage.storage
    data = await storage.get_data(key)
    data.pop("access_settings", None)
    await storage.set_data(key, data)

    loaded = await proxy.load_stack()

    assert loaded.intents == ["a"]
    assert loaded.access_settings is not None
    assert loaded.access_settings.user_ids == [456]


async def test_save_load_stack_with_contact_activity_time() -> None:
    proxy = make_proxy()
    user = User(
        user_id=1,
        first_name="Contact",
        is_bot=False,
        last_activity_time=datetime(2026, 1, 1, tzinfo=UTC),
    )
    stack = Stack(
        _id="contact",
        last_message_id="1",
        last_attachments=[ContactAttachment.factory(max_info=user)],
    )

    await proxy.save_stack(stack)
    loaded = await proxy.load_stack("contact")

    assert loaded.last_attachments == stack.last_attachments
