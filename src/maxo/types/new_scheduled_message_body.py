from datetime import datetime

from maxo.types.new_message_body import NewMessageBody


class NewScheduledMessageBody(NewMessageBody):
    """
    Тело запроса на создание или редактирование отложенного сообщения

    Args:
        scheduled_at: Запланированное время отправки в миллисекундах Unix. Укажите время в будущем, не позднее 365 дней с момента создания сообщения
    """

    scheduled_at: datetime
    """Запланированное время отправки в миллисекундах Unix. Укажите время в будущем, не позднее 365 дней с момента создания сообщения"""
