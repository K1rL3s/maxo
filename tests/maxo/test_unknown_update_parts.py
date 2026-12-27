from copy import deepcopy

import pytest
from adaptix.load_error import LoadError
from unihttp.http import HTTPResponse

from maxo import types
from maxo.enums import ChatAdminPermission, ChatType, MessageLinkType, VideoType
from maxo.methods import GetUpdates
from maxo.omit import Omittable, Omitted
from maxo.serialization import get_retort

_ADMIN_UPDATE = {
    "update_type": "bot_admin_permissions_changed",
    "timestamp": 1,
    "chat_id": 1,
    "user_id": 2,
    "bot_id": 3,
    "is_channel": True,
    "is_admin": True,
}


def test_update_keeps_text_and_known_parts(caplog: pytest.LogCaptureFixture) -> None:
    buttons = [
        [{"type": "future_button"}],
        [
            {"type": "message", "text": "first"},
            {"type": "future_button"},
            {"type": "message", "text": "last"},
        ],
        [],
    ]
    raw = {
        "update_type": "message_created",
        "timestamp": 1,
        "message": {
            "timestamp": 1,
            "recipient": {"chat_type": "dialog"},
            "body": {
                "mid": "m",
                "seq": 1,
                "text": "private text",
                "attachments": [
                    {
                        "type": "image",
                        "payload": {"photo_id": 1, "token": "t", "url": "u"},
                    },
                    {"type": "hologram", "payload": {"data": "private data"}},
                    {"type": "inline_keyboard", "payload": {"buttons": buttons}},
                ],
                "markup": [
                    {"type": "future_style"},
                    {"type": "strong", "from": 0, "length": 2},
                ],
            },
        },
    }
    original = deepcopy(raw)

    update = get_retort().load(raw, types.Updates)

    assert isinstance(update, types.MessageCreated)
    body = update.message.body
    assert body.text == "private text"
    photo, keyboard = body.unsafe_attachments
    assert isinstance(photo, types.PhotoAttachment)
    assert photo.payload.photo_id == 1
    assert isinstance(keyboard, types.InlineKeyboardAttachment)
    assert keyboard.payload.buttons == [
        [types.MessageButton(text="first"), types.MessageButton(text="last")],
        [],
    ]
    assert body.markup == [types.StrongMarkup(from_=0, length=2)]
    assert raw == original
    for tag in ("hologram", "future_style", "future_button"):
        assert tag in caplog.text
    assert "private" not in caplog.text


def test_get_updates_keeps_messages_with_new_enum_values() -> None:
    link = {"type": "quote", "message": {"mid": "quoted", "seq": 1}}
    video = {
        "type": "video",
        "video_type": "story",
        "payload": {"token": "t", "url": "u"},
    }
    message = {
        "update_type": "message_created",
        "timestamp": 2,
        "message": {
            "timestamp": 2,
            "recipient": {"chat_type": "forum"},
            "body": {"mid": "m", "seq": 2, "attachments": [video]},
            "link": link,
        },
    }
    comment = {
        "update_type": "comment_created",
        "timestamp": 3,
        "message": {
            "timestamp": 3,
            "recipient": {"chat_type": "channel"},
            "body": {"mid": "c", "seq": 3, "markup": [{"type": "future_style"}]},
            "link": link,
        },
    }
    response = HTTPResponse(
        status_code=200,
        headers={},
        cookies={},
        raw_response=None,
        data={"updates": [message, comment], "marker": 99},
    )

    result = GetUpdates().make_response(response, get_retort())

    assert result.marker == 99
    first, second = result.updates
    assert isinstance(first, types.MessageCreated)
    assert first.message.recipient.chat_type is ChatType.UNKNOWN
    assert first.message.unsafe_link.type is MessageLinkType.UNKNOWN
    assert first.message.body.video[0].video_type is VideoType.UNKNOWN
    assert isinstance(second, types.CommentCreated)
    assert second.message.recipient.chat_type is ChatType.CHANNEL
    assert second.message.unsafe_link.type is MessageLinkType.UNKNOWN
    assert second.message.body.markup == []


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({}, Omitted()),
        ({"permissions": None}, None),
        ({"permissions": ["future_right"]}, []),
        (
            {"permissions": ["view_stats", "future_right", "edit"]},
            [ChatAdminPermission.VIEW_STATS, ChatAdminPermission.EDIT],
        ),
    ],
    ids=("omitted", "null", "unknown-only", "mixed"),
)
def test_only_unknown_permissions_are_removed(
    fields: dict[str, object],
    expected: Omittable[list[ChatAdminPermission] | None],
) -> None:
    update = get_retort().load({**_ADMIN_UPDATE, **fields}, types.Updates)

    assert isinstance(update, types.BotAdminPermissionsChanged)
    assert update.permissions == expected


@pytest.mark.parametrize(
    ("model", "data"),
    [
        (types.Updates, {"update_type": "future_event", "timestamp": 1}),
        (types.AttachmentsRequests, {"type": "hologram"}),
        (list[types.Attachments], [{"type": "hologram"}]),
        (
            types.InlineKeyboardAttachmentRequestPayload,
            {"buttons": [[{"type": "new"}]]},
        ),
        (
            types.NewMessageBody,
            {
                "attachments": [
                    {
                        "type": "inline_keyboard",
                        "payload": {"buttons": [[{"type": "new"}]]},
                    },
                ],
            },
        ),
        (
            list[types.Attachments],
            [
                {
                    "type": "video",
                    "video_type": "story",
                    "payload": {"token": "t", "url": "u"},
                },
            ],
        ),
        (types.NewMessageLink, {"mid": "m", "type": "quote"}),
        (types.Recipient, {"chat_type": ""}),
        (types.Recipient, {"chat_type": 1}),
        (types.Keyboard, {"buttons": [None]}),
        (types.Keyboard, {"buttons": [[{"type": "callback", "text": "no payload"}]]}),
        (types.Updates, {**_ADMIN_UPDATE, "permissions": "edit"}),
    ],
)
def test_invalid_or_out_of_scope_data_still_fails(model: object, data: object) -> None:
    with pytest.raises(LoadError):
        get_retort().load(data, model)


@pytest.mark.parametrize(
    "fields",
    [
        {"attachments": [{"type": "image", "payload": {}}]},
        {"attachments": [{"payload": {}}]},
        {"attachments": [None]},
        {"markup": [{"type": "strong", "length": 2}]},
        {"attachments": [{"type": "inline_keyboard", "payload": {"buttons": None}}]},
        {"attachments": [{"type": "inline_keyboard", "payload": {"buttons": [None]}}]},
    ],
)
def test_malformed_message_parts_still_fail(fields: dict[str, object]) -> None:
    with pytest.raises(LoadError):
        get_retort().load({"mid": "m", "seq": 1, **fields}, types.MessageBody)


def test_unknown_chat_type_warns_once_and_round_trips_as_unknown(
    caplog: pytest.LogCaptureFixture,
) -> None:
    retort = get_retort()
    prefix = "dialog".ljust(64, "x")
    recipient = retort.load({"chat_type": prefix + "private"}, types.Recipient)
    dumped = retort.dump(recipient)

    assert dumped["chat_type"] == "unknown"
    assert retort.load(dumped, types.Recipient).chat_type is ChatType.UNKNOWN
    assert len(caplog.messages) == 1
    assert prefix in caplog.text
    assert "private" not in caplog.text
