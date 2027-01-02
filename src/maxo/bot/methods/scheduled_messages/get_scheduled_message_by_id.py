from maxo.bot.methods.base import MaxoMethod
from maxo.bot.methods.markers import Path
from maxo.types.scheduled_message import ScheduledMessage


class GetScheduledMessageById(MaxoMethod[ScheduledMessage]):
    """
    Получение отложенных сообщений или постов по ID

    Возвращает отложенное сообщение или пост по ID до момента отправки

    Args:
        message_id: ID отложенного сообщения (`mid`)

    Источник: https://dev.max.ru/docs-api/methods/GET/scheduled-messages/-messageId-
    """

    __url__ = "scheduled-messages/{message_id}"
    __method__ = "get"

    message_id: Path[str]
    """ID отложенного сообщения (`mid`)"""
