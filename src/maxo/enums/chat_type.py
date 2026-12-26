from enum import StrEnum


class ChatType(StrEnum):
    CHANNEL = "channel"
    CHAT = "chat"
    DIALOG = "dialog"
    UNKNOWN = "unknown"

    # Подражание aiogram
    PRIVATE = DIALOG
    GROUP = CHAT
    SUPERGROUP = CHAT
