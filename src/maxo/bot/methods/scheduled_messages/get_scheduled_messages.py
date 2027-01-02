from datetime import datetime

from maxo.bot.methods.base import MaxoMethod
from maxo.bot.methods.markers import Query
from maxo.omit import Omittable, Omitted
from maxo.types.scheduled_message_list import ScheduledMessageList


class GetScheduledMessages(MaxoMethod[ScheduledMessageList]):
    """
    Получение информации об отложенных сообщениях или постах

    Передайте `chat_id` или до 50 идентификаторов в `message_ids`. По ID чата бот-администратор получает сообщения от новых к старым

    Args:
        after: Время, начиная с которого будут запрошены все отложенные сообщения или посты, - вплоть до последнего опубликованного. Формат времени: Unix timestamp в миллисекундах
        before: Время, до которого будут запрошены все отложенные сообщения или посты, начиная с первого опубликованного. Формат времени: Unix timestamp в миллисекундах
        chat_id: ID чата или канала, из которого нужно получить отложенные сообщения или посты. Обязательный параметр, если не указан `message_ids`. Как получить ID - [в разделе «Получение chat_id»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)
        count: Максимальное количество отложенных сообщений или постов в ответе. Параметр актуален, если передан `chat_id`
        from_: Время в миллисекундах Unix. Используйте `before`
            _Устаревший параметр_
        message_ids: Список ID отложенных сообщений или постов, которые нужно получить (через запятую). В списке может быть максимум `50` ID. Обязательный параметр, если не указан `chat_id`
        to: Время в миллисекундах Unix. Используйте `after`
            _Устаревший параметр_

    Источник: https://dev.max.ru/docs-api/methods/GET/scheduled-messages
    """

    __url__ = "scheduled-messages"
    __method__ = "get"

    after: Query[Omittable[datetime]] = Omitted()
    """Время, начиная с которого будут запрошены все отложенные сообщения или посты, - вплоть до последнего опубликованного. Формат времени: Unix timestamp в миллисекундах"""
    before: Query[Omittable[datetime]] = Omitted()
    """Время, до которого будут запрошены все отложенные сообщения или посты, начиная с первого опубликованного. Формат времени: Unix timestamp в миллисекундах"""
    chat_id: Query[Omittable[int]] = Omitted()
    """ID чата или канала, из которого нужно получить отложенные сообщения или посты. Обязательный параметр, если не указан `message_ids`. Как получить ID - [в разделе «Получение chat_id»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)"""
    count: Query[Omittable[int]] = Omitted()
    """Максимальное количество отложенных сообщений или постов в ответе. Параметр актуален, если передан `chat_id`"""
    from_: Query[Omittable[datetime]] = Omitted()
    """
    Время в миллисекундах Unix. Используйте `before`

    _Устаревший параметр_
    """
    message_ids: Query[Omittable[list[str]]] = Omitted()
    """Список ID отложенных сообщений или постов, которые нужно получить (через запятую). В списке может быть максимум `50` ID. Обязательный параметр, если не указан `chat_id`"""
    to: Query[Omittable[datetime]] = Omitted()
    """
    Время в миллисекундах Unix. Используйте `after`

    _Устаревший параметр_
    """
