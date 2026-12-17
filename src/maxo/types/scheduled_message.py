from datetime import datetime
from typing import Self

from maxo.errors import AttributeIsEmptyError
from maxo.omit import Omittable, Omitted, is_defined
from maxo.types.base import MaxoType
from maxo.types.facades.scheduled_message import ScheduledMessageMethodsFacade
from maxo.types.linked_message import LinkedMessage
from maxo.types.message_body import MessageBody
from maxo.types.message_stat import MessageStat
from maxo.types.recipient import Recipient
from maxo.types.user import User


class ScheduledMessage(MaxoType, ScheduledMessageMethodsFacade):
    """
    Отложенное сообщение или пост до отправки. При переносе времени отправки и при публикации идентификатор `body.mid` меняется

    Args:
        body: Содержимое сообщения: текст и вложения. Может быть `null`, если сообщение содержит только пересланное сообщение
        link: Пересланное или ответное сообщение
        recipient: Получатель сообщения: пользователь или бот (для диалога), канал или чат
            **Обратите внимание**: все параметры в объекте относятся к получателю сообщения
        scheduled_at: Запланированное время отправки в миллисекундах Unix. Укажите время в будущем, не позднее 365 дней с момента создания сообщения
        sender: Отправитель сообщения: пользователь или бот
            **Обратите внимание**:
            - Все параметры в объекте относятся к отправителю сообщения
            - Объект отсутствует, если сообщение отправлено в канал
        stat: Статистика просмотров постов и репостов - возвращается только для каналов
        timestamp: Время создания сообщения в формате Unix timestamp в миллисекундах
        url: Публичная ссылка на пост в канале. Отсутствует для диалогов и групповых чатов
    """

    recipient: Recipient
    """
    Получатель сообщения: пользователь или бот (для диалога), канал или чат

    **Обратите внимание**: все параметры в объекте относятся к получателю сообщения
    """
    timestamp: datetime
    """Время создания сообщения в формате Unix timestamp в миллисекундах"""

    body: MessageBody | None = None
    """Содержимое сообщения: текст и вложения. Может быть `null`, если сообщение содержит только пересланное сообщение"""

    link: Omittable[LinkedMessage | None] = Omitted()
    """Пересланное или ответное сообщение"""
    scheduled_at: Omittable[datetime] = Omitted()
    """Запланированное время отправки в миллисекундах Unix. Укажите время в будущем, не позднее 365 дней с момента создания сообщения"""
    sender: Omittable[User | None] = Omitted()
    """
    Отправитель сообщения: пользователь или бот

    **Обратите внимание**:
        - Все параметры в объекте относятся к отправителю сообщения
        - Объект отсутствует, если сообщение отправлено в канал
    """
    stat: Omittable[MessageStat | None] = Omitted()
    """Статистика просмотров постов и репостов - возвращается только для каналов"""
    url: Omittable[str | None] = Omitted()
    """Публичная ссылка на пост в канале. Отсутствует для диалогов и групповых чатов"""

    @property
    def unsafe_body(self) -> MessageBody:
        if is_defined(self.body):
            return self.body

        raise AttributeIsEmptyError(
            obj=self,
            attr="body",
        )

    @property
    def unsafe_link(self) -> LinkedMessage:
        if is_defined(self.link):
            return self.link

        raise AttributeIsEmptyError(
            obj=self,
            attr="link",
        )

    @property
    def unsafe_scheduled_at(self) -> datetime:
        if is_defined(self.scheduled_at):
            return self.scheduled_at

        raise AttributeIsEmptyError(
            obj=self,
            attr="scheduled_at",
        )

    @property
    def unsafe_sender(self) -> User:
        if is_defined(self.sender):
            return self.sender

        raise AttributeIsEmptyError(
            obj=self,
            attr="sender",
        )

    @property
    def unsafe_stat(self) -> MessageStat:
        if is_defined(self.stat):
            return self.stat

        raise AttributeIsEmptyError(
            obj=self,
            attr="stat",
        )

    @property
    def unsafe_url(self) -> str:
        if is_defined(self.url):
            return self.url

        raise AttributeIsEmptyError(
            obj=self,
            attr="url",
        )

    @property
    def message(self) -> Self:
        return self
