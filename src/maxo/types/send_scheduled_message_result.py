from maxo.types.base import MaxoType
from maxo.types.scheduled_message import ScheduledMessage


class SendScheduledMessageResult(MaxoType):
    """
    Args:
        message:
    """

    message: ScheduledMessage
