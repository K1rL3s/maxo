from maxo.enums.update_type import UpdateType
from maxo.types.base import MaxUpdate
from maxo.types.facades.scheduled_message import ScheduledMessageMethodsFacade
from maxo.types.scheduled_message import ScheduledMessage


class ScheduledMessageEdited(MaxUpdate, ScheduledMessageMethodsFacade):
    """
    Изменено отложенное сообщение или пост

    Args:
        message: Изменено отложенное сообщение или пост
        type:
    """

    type = UpdateType.SCHEDULED_MESSAGE_EDITED

    message: ScheduledMessage
    """Изменено отложенное сообщение или пост"""
