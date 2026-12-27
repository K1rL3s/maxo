from enum import StrEnum


class ChatType(StrEnum):
    CHANNEL = "channel"
    CHAT = "chat"
    DIALOG = "dialog"

    PRIVATE = DIALOG
    GROUP = CHAT
    SUPERGROUP = CHAT
