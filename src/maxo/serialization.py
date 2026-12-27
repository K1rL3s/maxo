import dataclasses
import typing
from collections.abc import Container, Mapping
from datetime import UTC, datetime
from enum import StrEnum
from functools import cache
from typing import Any

from adaptix import Chain, P, Retort, dumper, loader, name_mapping
from adaptix.type_tools import exec_type_checking
from unihttp.serializers.adaptix.marker_tools import for_marker
from unihttp.serializers.adaptix.serialize import DEFAULT_RETORT

from maxo import loggers
from maxo._internal.adaptix import concat_provider, has_tag_provider, is_subclass
from maxo.bot.methods.base import MaxoMethod
from maxo.bot.methods.markers import QueryMarker
from maxo.enums import (
    AttachmentRequestType,
    AttachmentType,
    ButtonType,
    ChatAdminPermission,
    ChatType,
    MarkupElementType,
    MessageLinkType,
    UpdateType,
    VideoType,
)
from maxo.omit import Omitted
from maxo.types import (
    Attachments,
    AttachmentsRequests,
    AudioAttachment,
    AudioAttachmentRequest,
    BotAddedToChat,
    BotAdminPermissionsChanged,
    BotRemovedFromChat,
    BotStarted,
    BotStopped,
    CallbackButton,
    ChatTitleChanged,
    ClipboardButton,
    CommentCreated,
    CommentEdited,
    CommentRemoved,
    ContactAttachment,
    ContactAttachmentRequest,
    DialogCleared,
    DialogMuted,
    DialogRemoved,
    DialogUnmuted,
    EmphasizedMarkup,
    FacadeMaxoType,
    FileAttachment,
    FileAttachmentPayload,
    FileAttachmentRequest,
    HeadingMarkup,
    HighlightedMarkup,
    InlineButtons,
    InlineKeyboardAttachment,
    InlineKeyboardAttachmentRequest,
    LinkButton,
    LinkMarkup,
    LinkedMessage,
    LocationAttachment,
    LocationAttachmentRequest,
    MarkupElements,
    MessageBody,
    MessageButton,
    MessageCallback,
    MessageCreated,
    MessageEdited,
    MessageRemoved,
    MonospacedMarkup,
    OpenAppButton,
    PhotoAttachment,
    PhotoAttachmentRequest,
    QuoteMarkup,
    Recipient,
    RequestContactButton,
    RequestGeoLocationButton,
    ShareAttachment,
    ShareAttachmentRequest,
    StickerAttachment,
    StickerAttachmentRequest,
    StrikethroughMarkup,
    StrongMarkup,
    UnderlineMarkup,
    Updates,
    UploadMediaResult,
    UserAddedToChat,
    UserMentionMarkup,
    UserRemovedFromChat,
    VideoAttachment,
    VideoAttachmentRequest,
    base,
)

_UPDATE_TAGS: Mapping[type, UpdateType] = {
    BotAddedToChat: UpdateType.BOT_ADDED,
    BotAdminPermissionsChanged: UpdateType.BOT_ADMIN_PERMISSIONS_CHANGED,
    BotRemovedFromChat: UpdateType.BOT_REMOVED,
    BotStarted: UpdateType.BOT_STARTED,
    BotStopped: UpdateType.BOT_STOPPED,
    ChatTitleChanged: UpdateType.CHAT_TITLE_CHANGED,
    CommentCreated: UpdateType.COMMENT_CREATED,
    CommentEdited: UpdateType.COMMENT_EDITED,
    CommentRemoved: UpdateType.COMMENT_REMOVED,
    DialogCleared: UpdateType.DIALOG_CLEARED,
    DialogMuted: UpdateType.DIALOG_MUTED,
    DialogRemoved: UpdateType.DIALOG_REMOVED,
    DialogUnmuted: UpdateType.DIALOG_UNMUTED,
    MessageCallback: UpdateType.MESSAGE_CALLBACK,
    MessageCreated: UpdateType.MESSAGE_CREATED,
    MessageEdited: UpdateType.MESSAGE_EDITED,
    MessageRemoved: UpdateType.MESSAGE_REMOVED,
    UserAddedToChat: UpdateType.USER_ADDED,
    UserRemovedFromChat: UpdateType.USER_REMOVED,
}

_ATTACHMENT_TAGS: Mapping[type, AttachmentType] = {
    AudioAttachment: AttachmentType.AUDIO,
    ContactAttachment: AttachmentType.CONTACT,
    FileAttachment: AttachmentType.FILE,
    PhotoAttachment: AttachmentType.IMAGE,
    InlineKeyboardAttachment: AttachmentType.INLINE_KEYBOARD,
    LocationAttachment: AttachmentType.LOCATION,
    ShareAttachment: AttachmentType.SHARE,
    StickerAttachment: AttachmentType.STICKER,
    VideoAttachment: AttachmentType.VIDEO,
}

_MARKUP_TAGS: Mapping[type, MarkupElementType] = {
    EmphasizedMarkup: MarkupElementType.EMPHASIZED,
    LinkMarkup: MarkupElementType.LINK,
    MonospacedMarkup: MarkupElementType.MONOSPACED,
    StrikethroughMarkup: MarkupElementType.STRIKETHROUGH,
    StrongMarkup: MarkupElementType.STRONG,
    UnderlineMarkup: MarkupElementType.UNDERLINE,
    UserMentionMarkup: MarkupElementType.USER_MENTION,
    HeadingMarkup: MarkupElementType.HEADING,
    HighlightedMarkup: MarkupElementType.HIGHLIGHTED,
    QuoteMarkup: MarkupElementType.QUOTE,
}

_ATTACHMENT_REQUEST_TAGS: Mapping[type, AttachmentRequestType] = {
    PhotoAttachmentRequest: AttachmentRequestType.IMAGE,
    VideoAttachmentRequest: AttachmentRequestType.VIDEO,
    AudioAttachmentRequest: AttachmentRequestType.AUDIO,
    FileAttachmentRequest: AttachmentRequestType.FILE,
    StickerAttachmentRequest: AttachmentRequestType.STICKER,
    ContactAttachmentRequest: AttachmentRequestType.CONTACT,
    InlineKeyboardAttachmentRequest: AttachmentRequestType.INLINE_KEYBOARD,
    LocationAttachmentRequest: AttachmentRequestType.LOCATION,
    ShareAttachmentRequest: AttachmentRequestType.SHARE,
}

_BUTTON_TAGS: Mapping[type, ButtonType] = {
    CallbackButton: ButtonType.CALLBACK,
    LinkButton: ButtonType.LINK,
    RequestContactButton: ButtonType.REQUEST_CONTACT,
    RequestGeoLocationButton: ButtonType.REQUEST_GEO_LOCATION,
    OpenAppButton: ButtonType.OPEN_APP,
    MessageButton: ButtonType.MESSAGE,
    ClipboardButton: ButtonType.CLIPBOARD,
}

# (тип объединения, поле с тегом, {член: значение тега})
_TAG_GROUPS: tuple[tuple[Any, str, Mapping[type, Any]], ...] = (
    (Updates, "update_type", _UPDATE_TAGS),
    (Attachments, "type", _ATTACHMENT_TAGS),
    (MarkupElements, "type", _MARKUP_TAGS),
    (AttachmentsRequests, "type", _ATTACHMENT_REQUEST_TAGS),
    (InlineButtons, "type", _BUTTON_TAGS),
)

TAG_PROVIDERS = concat_provider(
    *(
        has_tag_provider(member, tag_field, value)
        for _union, tag_field, members in _TAG_GROUPS
        for member, value in members.items()
    ),
)


def _load_datetime(time: int) -> datetime:
    try:
        return datetime.fromtimestamp(time / 1000, tz=UTC)
    except (OSError, OverflowError, ValueError):
        if time > 0:
            return datetime.max.replace(tzinfo=UTC)
        return datetime.min.replace(tzinfo=UTC)


def create_retort() -> Retort:
    exec_type_checking(base)

    attachments_field = P[is_subclass(MessageBody)].attachments
    message_attachment = attachments_field[list[Attachments]][Attachments]
    extended = DEFAULT_RETORT.extend(
        recipe=[
            TAG_PROVIDERS,
            dumper(
                is_subclass(MaxoMethod),
                _omit_none_query_values,
                chain=Chain.FIRST,
            ),
            dumper(
                for_marker(QueryMarker, P[bool]),
                lambda flag: "true" if flag else "false",
            ),
            dumper(
                for_marker(QueryMarker, P[list[str]] | P[list[int]]),
                lambda seq: ",".join(str(el) for el in seq),
            ),
            dumper(P[datetime], lambda time: round(time.timestamp() * 1000)),
            dumper(
                P[AttachmentsRequests | Attachments],
                lambda x: x.to_request() if isinstance(x, Attachments) else x,
                chain=Chain.FIRST,
            ),
            loader(P[datetime], _load_datetime),
            loader(
                attachments_field,
                lambda items: _known_parts(items, _ATTACHMENT_TAGS, "Attachment"),
                chain=Chain.FIRST,
            ),
            loader(
                P[is_subclass(MessageBody)].markup,
                lambda items: _known_parts(items, _MARKUP_TAGS, "MarkupElement"),
                chain=Chain.FIRST,
            ),
            loader(
                message_attachment[InlineKeyboardAttachment].payload.buttons,
                _known_buttons,
                chain=Chain.FIRST,
            ),
            loader(
                P[BotAdminPermissionsChanged].permissions,
                _known_permissions,
                chain=Chain.FIRST,
            ),
            loader(
                P[Recipient].chat_type,
                lambda value: _enum_or_unknown(value, ChatType.UNKNOWN),
                chain=Chain.FIRST,
            ),
            loader(
                message_attachment[VideoAttachment].video_type,
                lambda value: _enum_or_unknown(value, VideoType.UNKNOWN),
                chain=Chain.FIRST,
            ),
            loader(
                P[is_subclass(LinkedMessage)].type,
                lambda value: _enum_or_unknown(value, MessageLinkType.UNKNOWN),
                chain=Chain.FIRST,
            ),
            name_mapping(UploadMediaResult, map={"file_id": "fileId"}),
            name_mapping(is_subclass(FacadeMaxoType), skip=["_bot"]),
            loader(P[is_subclass(FacadeMaxoType)]._bot, lambda v: v),  # noqa: SLF001
            dumper(P[is_subclass(FacadeMaxoType)]._bot, lambda v: v),  # noqa: SLF001
            name_mapping(FileAttachmentPayload, map={"file_id": "fileId"}),
        ],
    )

    return typing.cast(Retort, extended)


@cache
def get_retort() -> Retort:
    return create_retort()


def _omit_none_query_values(method: MaxoMethod[object]) -> MaxoMethod[object]:
    replacements = {
        field.name: Omitted()
        for field in dataclasses.fields(method)
        if any(
            isinstance(argument, QueryMarker)
            for argument in typing.get_args(field.type)
        )
        and getattr(method, field.name) is None
    }

    if not replacements:
        return method

    return dataclasses.replace(method, **replacements)


def _is_unknown(value: object, known: Container[str], name: str) -> bool:
    if not isinstance(value, str) or not value or value in known:
        return False
    loggers.methods.warning("Неизвестное значение %r для %s", value[:64], name)
    return True


def _known_parts(items: object, tags: Mapping[type, str], name: str) -> object:
    if not isinstance(items, list):
        return items
    known = tags.values()
    return [
        item
        for item in items
        if not isinstance(item, Mapping)
        or not _is_unknown(item.get("type"), known, name)
    ]


def _known_buttons(rows: object) -> object:
    if not isinstance(rows, list):
        return rows
    result = []
    for row in rows:
        buttons = _known_parts(row, _BUTTON_TAGS, "Button")
        if buttons or not row:
            result.append(buttons)
    return result


def _known_permissions(items: object) -> object:
    if not isinstance(items, list):
        return items
    return [
        item
        for item in items
        if not _is_unknown(item, ChatAdminPermission, "ChatAdminPermission")
    ]


def _enum_or_unknown(value: object, fallback: StrEnum) -> object:
    enum = type(fallback)
    if _is_unknown(value, enum, enum.__name__):
        return fallback.value
    return value
