from maxo.types.base import MaxoType
from maxo.types.scheduled_message import ScheduledMessage


class ScheduledMessageList(MaxoType):
    """
    Args:
        messages: Отложенные сообщения или посты. Вместо сообщения без содержимого MAX может вернуть `null`
    """

    messages: list[ScheduledMessage | None]
    """Отложенные сообщения или посты. Вместо сообщения без содержимого MAX может вернуть `null`"""
