import dataclasses
import typing
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from adaptix import Chain, P, Retort, dumper, loader, name_mapping
from adaptix.type_tools import exec_type_checking
from unihttp.serializers.adaptix.marker_tools import for_marker
from unihttp.serializers.adaptix.serialize import DEFAULT_RETORT

from maxo._internal.adaptix import concat_provider, has_tag_provider, is_subclass
from maxo.bot.defaults import BotDefaults
from maxo.bot.methods import (
    AnswerOnCallback,
    EditComment,
    EditMessage,
    EditScheduledMessage,
    SendComment,
    SendMessage,
    SendScheduledMessage,
)
from maxo.bot.methods.base import MaxoMethod
from maxo.bot.methods.markers import QueryMarker
from maxo.bot.warming_up import WarmingUpType, warming_up_retort
from maxo.enums import (
    AttachmentRequestType,
    AttachmentType,
    ButtonType,
    MarkupElementType,
    UpdateType,
)
from maxo.omit import Omitted, is_omitted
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
    FileAttachment,
    FileAttachmentPayload,
    FileAttachmentRequest,
    HeadingMarkup,
    HighlightedMarkup,
    InlineKeyboardAttachment,
    InlineKeyboardAttachmentRequest,
    LinkButton,
    LinkMarkup,
    LocationAttachment,
    LocationAttachmentRequest,
    MessageButton,
    MessageCallback,
    MessageCreated,
    MessageEdited,
    MessageRemoved,
    MonospacedMarkup,
    NewCommentBody,
    NewMessageBody,
    NewScheduledMessageBody,
    OpenAppButton,
    PhotoAttachment,
    PhotoAttachmentRequest,
    QuoteMarkup,
    RequestContactButton,
    RequestGeoLocationButton,
    ScheduledMessageCreated,
    ScheduledMessageEdited,
    ScheduledMessageFailed,
    ScheduledMessageRemoved,
    ShareAttachment,
    ShareAttachmentRequest,
    StickerAttachment,
    StickerAttachmentRequest,
    StrikethroughMarkup,
    StrongMarkup,
    UnderlineMarkup,
    UploadMediaResult,
    UserAddedToChat,
    UserMentionMarkup,
    UserRemovedFromChat,
    VideoAttachment,
    VideoAttachmentRequest,
    base,
)
from maxo.types.facades import base as facades_base, comment, message

if TYPE_CHECKING:
    from maxo import Bot


TAG_PROVIDERS = concat_provider(
    # ---> UpdateType <---
    has_tag_provider(BotAddedToChat, "update_type", UpdateType.BOT_ADDED),
    has_tag_provider(
        BotAdminPermissionsChanged,
        "update_type",
        UpdateType.BOT_ADMIN_PERMISSIONS_CHANGED,
    ),
    has_tag_provider(BotRemovedFromChat, "update_type", UpdateType.BOT_REMOVED),
    has_tag_provider(BotStarted, "update_type", UpdateType.BOT_STARTED),
    has_tag_provider(BotStopped, "update_type", UpdateType.BOT_STOPPED),
    has_tag_provider(ChatTitleChanged, "update_type", UpdateType.CHAT_TITLE_CHANGED),
    has_tag_provider(CommentCreated, "update_type", UpdateType.COMMENT_CREATED),
    has_tag_provider(CommentEdited, "update_type", UpdateType.COMMENT_EDITED),
    has_tag_provider(CommentRemoved, "update_type", UpdateType.COMMENT_REMOVED),
    has_tag_provider(DialogCleared, "update_type", UpdateType.DIALOG_CLEARED),
    has_tag_provider(DialogMuted, "update_type", UpdateType.DIALOG_MUTED),
    has_tag_provider(DialogRemoved, "update_type", UpdateType.DIALOG_REMOVED),
    has_tag_provider(DialogUnmuted, "update_type", UpdateType.DIALOG_UNMUTED),
    has_tag_provider(MessageCallback, "update_type", UpdateType.MESSAGE_CALLBACK),
    has_tag_provider(MessageCreated, "update_type", UpdateType.MESSAGE_CREATED),
    has_tag_provider(MessageEdited, "update_type", UpdateType.MESSAGE_EDITED),
    has_tag_provider(MessageRemoved, "update_type", UpdateType.MESSAGE_REMOVED),
    has_tag_provider(
        ScheduledMessageCreated,
        "update_type",
        UpdateType.SCHEDULED_MESSAGE_CREATED,
    ),
    has_tag_provider(
        ScheduledMessageEdited,
        "update_type",
        UpdateType.SCHEDULED_MESSAGE_EDITED,
    ),
    has_tag_provider(
        ScheduledMessageFailed,
        "update_type",
        UpdateType.SCHEDULED_MESSAGE_FAILED,
    ),
    has_tag_provider(
        ScheduledMessageRemoved,
        "update_type",
        UpdateType.SCHEDULED_MESSAGE_REMOVED,
    ),
    has_tag_provider(UserAddedToChat, "update_type", UpdateType.USER_ADDED),
    has_tag_provider(UserRemovedFromChat, "update_type", UpdateType.USER_REMOVED),
    # ---> AttachmentType <---
    has_tag_provider(AudioAttachment, "type", AttachmentType.AUDIO),
    has_tag_provider(ContactAttachment, "type", AttachmentType.CONTACT),
    has_tag_provider(FileAttachment, "type", AttachmentType.FILE),
    has_tag_provider(PhotoAttachment, "type", AttachmentType.IMAGE),
    has_tag_provider(InlineKeyboardAttachment, "type", AttachmentType.INLINE_KEYBOARD),
    has_tag_provider(LocationAttachment, "type", AttachmentType.LOCATION),
    has_tag_provider(ShareAttachment, "type", AttachmentType.SHARE),
    has_tag_provider(StickerAttachment, "type", AttachmentType.STICKER),
    has_tag_provider(VideoAttachment, "type", AttachmentType.VIDEO),
    # ---> MarkupElementType <---
    has_tag_provider(EmphasizedMarkup, "type", MarkupElementType.EMPHASIZED),
    has_tag_provider(LinkMarkup, "type", MarkupElementType.LINK),
    has_tag_provider(MonospacedMarkup, "type", MarkupElementType.MONOSPACED),
    has_tag_provider(StrikethroughMarkup, "type", MarkupElementType.STRIKETHROUGH),
    has_tag_provider(StrongMarkup, "type", MarkupElementType.STRONG),
    has_tag_provider(UnderlineMarkup, "type", MarkupElementType.UNDERLINE),
    has_tag_provider(UserMentionMarkup, "type", MarkupElementType.USER_MENTION),
    has_tag_provider(HeadingMarkup, "type", MarkupElementType.HEADING),
    has_tag_provider(HighlightedMarkup, "type", MarkupElementType.HIGHLIGHTED),
    has_tag_provider(QuoteMarkup, "type", MarkupElementType.QUOTE),
    # ---> AttachmentRequestType <---
    has_tag_provider(PhotoAttachmentRequest, "type", AttachmentRequestType.IMAGE),
    has_tag_provider(VideoAttachmentRequest, "type", AttachmentRequestType.VIDEO),
    has_tag_provider(AudioAttachmentRequest, "type", AttachmentRequestType.AUDIO),
    has_tag_provider(FileAttachmentRequest, "type", AttachmentRequestType.FILE),
    has_tag_provider(StickerAttachmentRequest, "type", AttachmentRequestType.STICKER),
    has_tag_provider(ContactAttachmentRequest, "type", AttachmentRequestType.CONTACT),
    has_tag_provider(
        InlineKeyboardAttachmentRequest,
        "type",
        AttachmentRequestType.INLINE_KEYBOARD,
    ),
    has_tag_provider(LocationAttachmentRequest, "type", AttachmentRequestType.LOCATION),
    has_tag_provider(ShareAttachmentRequest, "type", AttachmentRequestType.SHARE),
    # ---> KeyboardButtonType <---
    has_tag_provider(CallbackButton, "type", ButtonType.CALLBACK),
    has_tag_provider(LinkButton, "type", ButtonType.LINK),
    has_tag_provider(RequestContactButton, "type", ButtonType.REQUEST_CONTACT),
    has_tag_provider(RequestGeoLocationButton, "type", ButtonType.REQUEST_GEO_LOCATION),
    has_tag_provider(OpenAppButton, "type", ButtonType.OPEN_APP),
    has_tag_provider(MessageButton, "type", ButtonType.MESSAGE),
    has_tag_provider(ClipboardButton, "type", ButtonType.CLIPBOARD),
)


TypesWithFormat: typing.TypeAlias = (
    SendMessage
    | EditMessage
    | SendScheduledMessage
    | EditScheduledMessage
    | NewScheduledMessageBody
    | SendComment
    | EditComment
    | NewMessageBody
    | NewCommentBody
)
TypesWithLinkPreview: typing.TypeAlias = (
    AnswerOnCallback | SendMessage | SendComment | SendScheduledMessage
)
TypesWithDefaults: typing.TypeAlias = TypesWithFormat | TypesWithLinkPreview


def _create_retort(*, defaults: BotDefaults | None = None) -> Retort:
    if defaults is None:
        defaults = BotDefaults()

    def _set_method_defaults(method: TypesWithDefaults) -> TypesWithDefaults:
        if isinstance(method, TypesWithFormat) and is_omitted(method.format):
            method = dataclasses.replace(method, format=defaults.text_format)

        disable_link_preview = defaults.disable_link_preview
        if (
            isinstance(method, TypesWithLinkPreview)
            and is_omitted(method.disable_link_preview)
            and not is_omitted(disable_link_preview)
        ):
            method = dataclasses.replace(
                method,
                disable_link_preview=disable_link_preview,
            )
        return method

    def _load_datetime(time: int) -> datetime:
        try:
            return datetime.fromtimestamp(time / 1000, tz=UTC)
        except (OSError, OverflowError, ValueError):
            if time > 0:
                return datetime.max.replace(tzinfo=UTC)
            return datetime.min.replace(tzinfo=UTC)

    exec_type_checking(base)
    exec_type_checking(facades_base)
    exec_type_checking(comment)
    exec_type_checking(message)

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
                P[*typing.get_args(TypesWithDefaults)],
                _set_method_defaults,
                chain=Chain.FIRST,
            ),
            dumper(
                P[AttachmentsRequests | Attachments],
                lambda x: x.to_request() if isinstance(x, Attachments) else x,
                chain=Chain.FIRST,
            ),
            loader(P[datetime], _load_datetime),
            name_mapping(
                SendScheduledMessage,
                map={"idempotency_key": "Idempotency-key"},
            ),
            name_mapping(UploadMediaResult, map={"file_id": "fileId"}),
            name_mapping(FileAttachmentPayload, map={"file_id": "fileId"}),
        ],
    )

    return typing.cast(Retort, extended)


def create_retort(
    *,
    defaults: BotDefaults | None = None,
    warming_up: bool = True,
) -> Retort:
    retort = _create_retort(defaults=defaults)

    if warming_up:
        retort = warming_up_retort(retort, warming_up=WarmingUpType.TYPES)
        retort = warming_up_retort(retort, warming_up=WarmingUpType.METHOD)

    return retort


def create_retort_with_bot(
    bot: "Bot",
    *,
    defaults: BotDefaults | None = None,
    warming_up: bool = True,
) -> Retort:
    def _load_bot[T: base.MaxoType](x: T) -> T:
        return x.as_(bot)

    retort = _create_retort(defaults=defaults)

    retort = retort.extend(
        recipe=[loader(is_subclass(base.MaxoType), _load_bot, Chain.LAST)],
    )

    if warming_up:
        retort = warming_up_retort(retort, warming_up=WarmingUpType.TYPES)
        retort = warming_up_retort(retort, warming_up=WarmingUpType.METHOD)

    return retort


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
