from maxo.bot.methods.base import MaxoMethod
from maxo.bot.methods.markers import Query
from maxo.types.simple_query_result import SimpleQueryResult


class DeleteScheduledMessage(MaxoMethod[SimpleQueryResult]):
    """
    Удаление отложенных сообщений или постов

    Удаление доступно до отправки. После публикации используйте `DELETE /messages` с новым ID

    Args:
        message_id: ID удаляемого отложенного сообщения

    Источник: https://dev.max.ru/docs-api/methods/DELETE/scheduled-messages
    """

    __url__ = "scheduled-messages"
    __method__ = "delete"

    message_id: Query[str]
    """ID удаляемого отложенного сообщения"""
