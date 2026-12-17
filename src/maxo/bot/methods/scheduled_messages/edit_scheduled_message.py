from datetime import datetime

from unihttp.http import HTTPRequest
from unihttp.serialize import RequestDumper

from maxo.bot.methods.base import MaxoMethod
from maxo.bot.methods.markers import Body, Query
from maxo.enums.text_format import TextFormat
from maxo.omit import Omittable, Omitted
from maxo.types.attachments import Attachments, AttachmentsRequests
from maxo.types.new_message_link import NewMessageLink
from maxo.types.scheduled_message import ScheduledMessage


class EditScheduledMessage(MaxoMethod[ScheduledMessage]):
    """
    Редактирование отложенных сообщений или постов

    Передайте содержимое сообщения вместе с новым временем отправки. При изменении времени меняется и `body.mid`. Для следующих запросов используйте ID из ответа

    Args:
        attachments: Вложения сообщения. Если поле пустое или равно `null`, изменений не произойдёт. Если массив пуст, все вложения будут удалены
        format: Разметка текста сообщения. Подробнее - в разделе [Форматирование](https://dev.max.ru/docs-api/use-cases/sending-messages/text-formatting)
        link: Ссылка на сообщение в чате или пост в канале. Ссылки на комментарии к постам в каналах не поддержаны
        message_id: ID редактируемого отложенного сообщения или поста
        notify: Для каналов всегда отправляйте запрос с `notify = true` или без этого поля. Отключить push-уведомления в каналах нельзя
            В групповых чатах и диалогах, если `notify = true` или поле отсутствует, уведомление отобразится пользователю
            При `notify = false` отображение push-уведомлений зависит от платформы:
            - **Десктоп-клиент и веб-приложение на iOS**. В диалогах и групповых чатах при `notify = false` уведомления не отображаются
            - **Приложение на Android**. В диалогах при `notify = false` уведомления не отображаются. В групповых чатах при `notify = false` уведомления не отображаются, только если приложение МАХ свёрнуто или закрыто. Если приложение открыто, пользователь увидит уведомление
            - **Веб-приложение**. Управление отображением уведомлений с помощью параметра `notify` не поддержано
        scheduled_at: Запланированное время отправки в миллисекундах Unix. Укажите время в будущем, не позднее 365 дней с момента создания сообщения
        text: Текст сообщения, до 4000 символов

    Источник: https://dev.max.ru/docs-api/methods/PUT/scheduled-messages
    """

    __url__ = "scheduled-messages"
    __method__ = "put"

    message_id: Query[str]
    """ID редактируемого отложенного сообщения или поста"""

    scheduled_at: Body[datetime]
    """Запланированное время отправки в миллисекундах Unix. Укажите время в будущем, не позднее 365 дней с момента создания сообщения"""
    attachments: Body[list[AttachmentsRequests | Attachments] | None] = None
    """Вложения сообщения. Если поле пустое или равно `null`, изменений не произойдёт. Если массив пуст, все вложения будут удалены"""
    link: Body[NewMessageLink | None] = None
    """Ссылка на сообщение в чате или пост в канале. Ссылки на комментарии к постам в каналах не поддержаны"""
    text: Body[str | None] = None
    """Текст сообщения, до 4000 символов"""
    format: Body[Omittable[TextFormat | None]] = Omitted()
    """Разметка текста сообщения. Подробнее - в разделе [Форматирование](https://dev.max.ru/docs-api/use-cases/sending-messages/text-formatting)"""
    notify: Body[Omittable[bool]] = Omitted()
    """
    Для каналов всегда отправляйте запрос с `notify = true` или без этого поля. Отключить push-уведомления в каналах нельзя

    В групповых чатах и диалогах, если `notify = true` или поле отсутствует, уведомление отобразится пользователю

    При `notify = false` отображение push-уведомлений зависит от платформы:
    - **Десктоп-клиент и веб-приложение на iOS**. В диалогах и групповых чатах при `notify = false` уведомления не отображаются
    - **Приложение на Android**. В диалогах при `notify = false` уведомления не отображаются. В групповых чатах при `notify = false` уведомления не отображаются, только если приложение МАХ свёрнуто или закрыто. Если приложение открыто, пользователь увидит уведомление
    - **Веб-приложение**. Управление отображением уведомлений с помощью параметра `notify` не поддержано
    """

    def __post_init__(self) -> None:
        MaxoMethod.__post_init__(self)
        self._validate_content()

    def build_http_request(self, request_dumper: RequestDumper) -> HTTPRequest:
        self._validate_content()
        return MaxoMethod.build_http_request(self, request_dumper)

    def _validate_content(self) -> None:
        if not self.text and not self.attachments and self.link is None:
            raise ValueError(
                "При переносе сообщения передайте text, attachments или link",
            )
