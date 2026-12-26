from dataclasses import fields
from datetime import timedelta
from string import Formatter
from typing import get_args, get_type_hints

import pytest
from unihttp.http import UploadFile
from unihttp.markers import Marker

from maxo.bot import methods
from maxo.enums import SenderAction, TextFormat, UploadType
from maxo.serialization import get_retort
from maxo.types import BotCommand, ChatAdmin
from tests.constants import NOW

_INPUTS: dict[str, object] = {
    "action": SenderAction.TYPING_ON,
    "admins": [ChatAdmin(user_id=7, permissions=[])],
    "after": NOW,
    "attachments": [],
    "before": NOW + timedelta(seconds=1),
    "block": True,
    "callback_id": "cb",
    "chat_id": -10,
    "chat_link": "public",
    "commands": [BotCommand(name="greet")],
    "comment_id": "c",
    "comment_ids": ["one", "two"],
    "count": 2,
    "description": "test",
    "disable_link_preview": False,
    "file": UploadFile(file=b"bytes", filename="photo.png"),
    "first_name": "Ada",
    "format": TextFormat.MARKDOWN,
    "from_": NOW + timedelta(seconds=2),
    "icon": None,
    "last_name": None,
    "limit": 1,
    "link": None,
    "marker": 45,
    "message": None,
    "message_id": "m",
    "message_ids": ["m", "n"],
    "notification": "ok",
    "notify": False,
    "photo": None,
    "pin": "m",
    "secret": "sample",
    "text": "Test",
    "timeout": 2,
    "title": "title",
    "to": NOW + timedelta(seconds=3),
    "type": UploadType.IMAGE,
    "types": ["message_created", "bot_started"],
    "update_types": ["message_created"],
    "upload_url": "https://upload.example/test",
    "url": "https://example.test",
    "user_id": 7,
    "user_ids": [7, 8],
    "video_token": "v",
}

_CHAT: dict[str, object] = {"chat_id": -10}
_MESSAGE: dict[str, object] = {"message_id": "m"}
_COMMENT_BODY: dict[str, object] = {"link": None, "text": "Test", "format": "markdown"}
_MESSAGE_BODY = {**_COMMENT_BODY, "attachments": [], "notify": False}
_ALIASES = {"DeleteAdmin", "SetAdmins"}

type Sections = dict[str, dict[str, object]]

_CONTRACTS: dict[str, tuple[str, str, Sections]] = {
    "AddMembers": (
        "post",
        "chats/{chat_id}/members",
        {"path": _CHAT, "body": {"user_ids": [7, 8]}},
    ),
    "AnswerOnCallback": (
        "post",
        "answers",
        {
            "query": {"callback_id": "cb", "disable_link_preview": "false"},
            "body": {"message": None, "notification": "ok"},
        },
    ),
    "DeleteAdmins": (
        "delete",
        "chats/{chat_id}/members/admins/{user_id}",
        {"path": {"chat_id": -10, "user_id": 7}},
    ),
    "DeleteChat": ("delete", "chats/{chat_id}", {"path": _CHAT}),
    "DeleteComment": (
        "delete",
        "messages/{message_id}/comments",
        {"path": _MESSAGE, "query": {"comment_id": "c"}},
    ),
    "DeleteMessage": ("delete", "messages", {"query": _MESSAGE}),
    "EditBotInfo": (
        "patch",
        "me",
        {
            "body": {
                "first_name": "Ada",
                "last_name": None,
                "description": "test",
                "commands": [{"name": "greet"}],
                "photo": None,
            },
        },
    ),
    "EditChat": (
        "patch",
        "chats/{chat_id}",
        {
            "path": _CHAT,
            "body": {
                "description": "test",
                "icon": None,
                "notify": False,
                "pin": "m",
                "title": "title",
            },
        },
    ),
    "EditComment": (
        "put",
        "messages/{message_id}/comments",
        {"path": _MESSAGE, "query": {"comment_id": "c"}, "body": _COMMENT_BODY},
    ),
    "EditMessage": ("put", "messages", {"query": _MESSAGE, "body": _MESSAGE_BODY}),
    "EditMyCommands": (
        "patch",
        "me/commands",
        {"body": {"commands": [{"name": "greet"}]}},
    ),
    "GetAdmins": ("get", "chats/{chat_id}/members/admins", {"path": _CHAT}),
    "GetChat": ("get", "chats/{chat_id}", {"path": _CHAT}),
    "GetChatByLink": ("get", "chats/{chat_link}", {"path": {"chat_link": "public"}}),
    "GetChats": ("get", "chats", {"query": {"count": 2, "marker": 45}}),
    "GetCommentById": (
        "get",
        "messages/{message_id}/comments/{comment_id}",
        {"path": {"message_id": "m", "comment_id": "c"}},
    ),
    "GetComments": (
        "get",
        "messages/{message_id}/comments",
        {
            "path": _MESSAGE,
            "query": {
                "after": 1767225600000,
                "before": 1767225601000,
                "comment_ids": "one,two",
                "count": 2,
            },
        },
    ),
    "GetMembers": (
        "get",
        "chats/{chat_id}/members",
        {"path": _CHAT, "query": {"count": 2, "marker": 45, "user_ids": "7,8"}},
    ),
    "GetMembership": ("get", "chats/{chat_id}/members/me", {"path": _CHAT}),
    "GetMessageById": ("get", "messages/{message_id}", {"path": _MESSAGE}),
    "GetMessages": (
        "get",
        "messages",
        {
            "query": {
                "after": 1767225600000,
                "before": 1767225601000,
                "chat_id": -10,
                "count": 2,
                "from": 1767225602000,
                "message_ids": "m,n",
                "to": 1767225603000,
            },
        },
    ),
    "GetMyInfo": ("get", "me", {}),
    "GetPinnedMessage": ("get", "chats/{chat_id}/pin", {"path": _CHAT}),
    "GetSubscriptions": ("get", "subscriptions", {}),
    "GetUpdates": (
        "get",
        "updates",
        {
            "query": {
                "limit": 1,
                "marker": 45,
                "timeout": 2,
                "types": "message_created,bot_started",
            },
        },
    ),
    "GetUploadUrl": ("post", "uploads", {"query": {"type": "image"}}),
    "GetVideoAttachmentDetails": (
        "get",
        "videos/{video_token}",
        {"path": {"video_token": "v"}},
    ),
    "LeaveChat": ("delete", "chats/{chat_id}/members/me", {"path": _CHAT}),
    "PinMessage": (
        "put",
        "chats/{chat_id}/pin",
        {"path": _CHAT, "body": {"message_id": "m", "notify": False}},
    ),
    "PostAdmins": (
        "post",
        "chats/{chat_id}/members/admins",
        {
            "path": _CHAT,
            "body": {"admins": [{"permissions": [], "user_id": 7}], "marker": 45},
        },
    ),
    "RemoveMember": (
        "delete",
        "chats/{chat_id}/members",
        {"path": _CHAT, "query": {"user_id": 7, "block": "true"}},
    ),
    "SendAction": (
        "post",
        "chats/{chat_id}/actions",
        {"path": _CHAT, "body": {"action": "typing_on"}},
    ),
    "SendComment": (
        "post",
        "messages/{message_id}/comments",
        {
            "path": _MESSAGE,
            "query": {"disable_link_preview": "false"},
            "body": _COMMENT_BODY,
        },
    ),
    "SendMessage": (
        "post",
        "messages",
        {
            "query": {"chat_id": -10, "disable_link_preview": "false", "user_id": 7},
            "body": _MESSAGE_BODY,
        },
    ),
    "Subscribe": (
        "post",
        "subscriptions",
        {
            "body": {
                "url": "https://example.test",
                "secret": "sample",
                "update_types": ["message_created"],
            },
        },
    ),
    "UnpinMessage": ("delete", "chats/{chat_id}/pin", {"path": _CHAT}),
    "Unsubscribe": (
        "delete",
        "subscriptions",
        {"query": {"url": "https://example.test"}},
    ),
    "UploadMedia": (
        "post",
        "{upload_url}",
        {
            "path": {"upload_url": "https://upload.example/test"},
            "file": {"file": ("photo.png", b"bytes", "application/octet-stream")},
        },
    ),
}


def test_exported_methods_have_distinct_routes_except_aliases() -> None:
    assert methods.DeleteAdmin is methods.DeleteAdmins
    assert methods.SetAdmins is methods.PostAdmins
    assert set(methods.__all__) == _CONTRACTS.keys() | _ALIASES
    classes = {getattr(methods, name) for name in methods.__all__}
    assert len({(cls.__method__, cls.__url__) for cls in classes}) == len(classes)


@pytest.mark.parametrize("name", sorted(set(methods.__all__) - _ALIASES))
def test_method_request_contract(name: str) -> None:
    cls = getattr(methods, name)
    verb, url, expected = _CONTRACTS[name]
    assert cls.__method__ == verb
    assert cls.__url__ == url

    hints = get_type_hints(cls, include_extras=True)
    inputs = {}
    for field in fields(cls):
        (marker,) = [m for m in get_args(hints[field.name]) if isinstance(m, Marker)]
        wire_name = "from" if field.name == "from_" else field.name
        assert wire_name in expected.get(marker.name, {})
        inputs[field.name] = _INPUTS[field.name]

    sections = get_retort().dump(cls(**inputs))
    assert sections == expected
    placeholders = {key for _, key, _, _ in Formatter().parse(cls.__url__) if key}
    assert placeholders == sections.get("path", {}).keys()
