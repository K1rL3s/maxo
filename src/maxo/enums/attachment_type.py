from enum import StrEnum
from typing import TypeAlias


class AttachmentType(StrEnum):
    """Общая схема, представляющая вложение сообщения"""

    TEXT = "text"
    UNKNOWN = "unknown"
    AUDIO = "audio"
    CONTACT = "contact"
    FILE = "file"
    IMAGE = "image"
    INLINE_KEYBOARD = "inline_keyboard"
    LOCATION = "location"
    SHARE = "share"
    STICKER = "sticker"
    VIDEO = "video"

    DOCUMENT = FILE
    PHOTO = IMAGE


ContentType: TypeAlias = AttachmentType
