from dataclasses import dataclass, field

SKIP_SCHEMAS: frozenset[str] = frozenset(
    {
        "ActionRequestBody",
        "BotCommandsPatch",
        "BotPatch",
        "CallbackAnswer",
        "ChatPatch",
        "PinMessageBody",
        "PhotoTokens",
        "SubscriptionRequestBody",
        "UserIdsList",
        "ChatButton",
        "Error",
    },
)

SKIP_ENUMS: frozenset[str] = frozenset(
    {
        "Intent",
    },
)

SKIP_OPERATIONS: frozenset[str] = frozenset(
    {
        "GetChats",
    },
)


INLINE_ALIASES: dict[str, str] = {
    "Bigint": "int",
    "ChatId": "int",
    "MessageId": "str",
    "SubscriptionUrl": "str",
    "Url": "str",
    "UserId": "int",
}

REPLACED_BASES: dict[str, str] = {
    "Update": "MaxUpdate",
}

UPDATE_BASE_SCHEMA = "Update"

UPDATE_CLASS_SUFFIX = "Update"

UPDATE_TYPE_ATTR = "type"

ROOT_BASE_CLASS = "MaxoType"

FACADE_ROOT_BASE_CLASS = "FacadeMaxoType"

MODEL_BASE_OVERRIDES: dict[str, str] = {
    "CommentLinkedMessage": "LinkedMessage",
    "CommentMessage": "Message",
    "CommentMessageBody": "MessageBody",
}

TIMESTAMP_HINTS: tuple[str, ...] = ("time", "timestamp", "date", "время")

METHOD_FIELD_TYPES: dict[tuple[str, str], str] = {
    ("AddMembers", "user_ids"): "list[int]",
    ("GetMessages", "message_ids"): "list[str] | None",
}

METHOD_FIELD_DESCRIPTIONS: dict[tuple[str, str], str] = {
    (
        "SendMessage",
        "attachments",
    ): "Вложения отправляемого сообщения. Пустое значение означает, что вложений нет",
    ("EditMessage", "text"): (
        "Новый текст сообщения, до 4000 символов. `null` оставляет текст без "
        "изменений, пустая строка удаляет его"
    ),
}

DEPRECATED_METHODS: dict[str, str] = {
    "AddMembers": "MAX удалил POST /chats/{chatId}/members 30 сентября 2026",
}


@dataclass(slots=True, frozen=True)
class FieldOverride:
    ref: str | None = None
    annotation: str | None = None
    omittable: bool | None = None
    comment: str | None = None


MODEL_FIELD_OVERRIDES: dict[tuple[str, str], FieldOverride] = {
    ("CommentCreated", "message"): FieldOverride(ref="CommentMessage"),
    ("CommentEdited", "message"): FieldOverride(ref="CommentMessage"),
    ("CommentLinkedMessage", "message"): FieldOverride(
        comment="type: ignore[mutable-override]",
    ),
    ("CommentMessage", "body"): FieldOverride(
        comment="type: ignore[mutable-override]",
    ),
    ("CommentMessage", "link"): FieldOverride(
        comment="type: ignore[mutable-override]",
    ),
    ("MessageButton", "text"): FieldOverride(
        omittable=True,
        comment="type: ignore[assignment]",
    ),
    ("PhotoAttachmentRequestPayload", "photos"): FieldOverride(
        annotation="list[PhotoToken] | None",
    ),
    ("User", "last_activity_time"): FieldOverride(omittable=True),
    ("User", "name"): FieldOverride(omittable=True),
    ("User", "username"): FieldOverride(omittable=False),
    ("VideoAttachmentDetails", "thumbnail"): FieldOverride(ref="VideoThumbnail"),
}


@dataclass(slots=True, frozen=True)
class UnionAlias:
    name: str
    base: str | None = None
    include: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    sort: bool = True
    annotate: bool = False


@dataclass(slots=True, frozen=True)
class UnionFile:
    module: str
    aliases: tuple[UnionAlias, ...]


_MEDIA = ("PhotoAttachment", "VideoAttachment", "AudioAttachment", "FileAttachment")
_MEDIA_REQUESTS = tuple(f"{name}Request" for name in _MEDIA)

UNION_FILES: tuple[UnionFile, ...] = (
    UnionFile(
        module="attachments",
        aliases=(
            UnionAlias(name="MediaAttachments", include=_MEDIA, sort=False),
            UnionAlias(
                name="Attachments",
                base="Attachment",
                include=("MediaAttachments",),
                exclude=_MEDIA,
                sort=False,
            ),
            UnionAlias(
                name="MediaAttachmentsRequests",
                include=_MEDIA_REQUESTS,
                sort=False,
            ),
            UnionAlias(
                name="AttachmentsRequests",
                base="AttachmentRequest",
                include=("MediaAttachmentsRequests",),
                exclude=_MEDIA_REQUESTS,
                sort=False,
            ),
        ),
    ),
    UnionFile(
        module="buttons",
        aliases=(UnionAlias(name="InlineButtons", base="Button"),),
    ),
    UnionFile(
        module="markup_elements",
        aliases=(UnionAlias(name="MarkupElements", base="MarkupElement"),),
    ),
    UnionFile(
        module="updates",
        aliases=(UnionAlias(name="Updates", base="Update", annotate=True),),
    ),
)

BASE_TO_UNION: dict[str, str] = {
    "Attachment": "Attachments",
    "AttachmentRequest": "AttachmentsRequests | Attachments",
    "Button": "InlineButtons",
    "MarkupElement": "MarkupElements",
    "Update": "Updates",
}


@dataclass(slots=True, frozen=True)
class EnumMember:
    name: str
    value: str
    alias_of: str | None = None


@dataclass(slots=True, frozen=True)
class EnumExtras:
    leading: tuple[EnumMember, ...] = ()
    trailing: tuple[EnumMember, ...] = ()
    aliases: tuple[EnumMember, ...] = ()
    type_aliases: tuple[str, ...] = ()


ENUM_EXTRAS: dict[str, EnumExtras] = {
    "AttachmentType": EnumExtras(
        leading=(
            EnumMember(name="TEXT", value="text"),
            EnumMember(name="UNKNOWN", value="unknown"),
        ),
        aliases=(
            EnumMember(name="DOCUMENT", value="file", alias_of="FILE"),
            EnumMember(name="PHOTO", value="image", alias_of="IMAGE"),
        ),
        type_aliases=("ContentType",),
    ),
    "ChatType": EnumExtras(
        aliases=(
            EnumMember(name="PRIVATE", value="dialog", alias_of="DIALOG"),
            EnumMember(name="GROUP", value="chat", alias_of="CHAT"),
            EnumMember(name="SUPERGROUP", value="chat", alias_of="CHAT"),
        ),
    ),
    "TextFormat": EnumExtras(type_aliases=("ParseMode",)),
}


CLASS_MIXINS: dict[str, tuple[str, ...]] = {
    "BotAddedToChat": ("ChatMethodsFacade",),
    "BotAdminPermissionsChanged": ("ChatMethodsFacade",),
    "BotRemovedFromChat": ("ChatMethodsFacade",),
    "BotStarted": ("ChatMethodsFacade",),
    "BotStopped": ("ChatMethodsFacade",),
    "ChatTitleChanged": ("ChatMethodsFacade",),
    "CommentCreated": ("CommentMethodsFacade",),
    "CommentEdited": ("CommentMethodsFacade",),
    "CommentMessage": ("CommentMethodsFacade",),
    "CommentRemoved": ("ChatMethodsFacade",),
    "DialogCleared": ("ChatMethodsFacade",),
    "DialogMuted": ("ChatMethodsFacade",),
    "DialogRemoved": ("ChatMethodsFacade",),
    "DialogUnmuted": ("ChatMethodsFacade",),
    "Message": ("MessageMethodsFacade",),
    "MessageCallback": ("CallbackMethodsFacade", "MessageMethodsFacade"),
    "MessageCreated": ("MessageMethodsFacade",),
    "MessageEdited": ("MessageMethodsFacade",),
    "MessageRemoved": ("ChatMethodsFacade",),
    "UserAddedToChat": ("ChatMethodsFacade",),
    "UserRemovedFromChat": ("ChatMethodsFacade",),
}

FACADES_MODULE = "maxo.types.facades"


@dataclass(slots=True, frozen=True)
class ExtraExport:
    module: str
    names: tuple[str, ...] = field(default_factory=tuple)
    deprecated: bool = False


TYPE_ALIASES: dict[str, tuple[str, ...]] = {
    "MessageCallback": ("CallbackQuery",),
}

TYPES_EXTRA_EXPORTS: tuple[ExtraExport, ...] = (
    ExtraExport(
        module="base",
        names=(
            "BaseUpdate",
            "FacadeMaxoType",
            "MaxUpdate",
            "MaxoType",
        ),
    ),
    ExtraExport(module="binding", names=("bind_bot",)),
    ExtraExport(
        module="clear_subscriptions_result",
        names=("ClearSubscriptionsResult",),
    ),
    ExtraExport(module="upload_media_result", names=("UploadMediaResult",)),
)

METHODS_EXTRA_EXPORTS: tuple[ExtraExport, ...] = (
    ExtraExport(module="bots.edit_bot_info", names=("EditBotInfo",), deprecated=True),
    ExtraExport(module="chats.delete_admin", names=("DeleteAdmin",)),
    ExtraExport(module="chats.delete_chat", names=("DeleteChat",), deprecated=True),
    ExtraExport(
        module="chats.get_chat_by_link",
        names=("GetChatByLink",),
        deprecated=True,
    ),
    ExtraExport(module="chats.get_chats", names=("GetChats",), deprecated=True),
    ExtraExport(module="chats.set_admins", names=("SetAdmins",)),
    ExtraExport(module="upload.upload_media", names=("UploadMedia",)),
)
