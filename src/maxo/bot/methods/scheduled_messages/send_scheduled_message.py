from datetime import datetime

from maxo.bot.methods.base import MaxoMethod
from maxo.bot.methods.markers import Body, Header, Query
from maxo.enums.text_format import TextFormat
from maxo.omit import Omittable, Omitted
from maxo.types.attachments import Attachments, AttachmentsRequests
from maxo.types.new_message_link import NewMessageLink
from maxo.types.send_scheduled_message_result import SendScheduledMessageResult


class SendScheduledMessage(MaxoMethod[SendScheduledMessageResult]):
    """
    Отправка отложенных сообщений или постов

    Укажите `user_id` для диалога или `chat_id` для чата или канала. Повторный запрос с тем же ключом идемпотентности может создать дубликат. Допускается до двух сообщений в секунду в один чат или канал

    Args:
        attachments: Вложения отложенного сообщения
        chat_id: Если отложенное сообщение отправляется в чат или канал, укажите ID этого чата или канала. Как получить ID - [в разделе «Получение chat_id»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)
        disable_link_preview: Если `true`, сервер не будет генерировать превью для ссылок в тексте сообщения или поста
        format: Разметка текста сообщения. Подробнее - в разделе [Форматирование](https://dev.max.ru/docs-api/use-cases/sending-messages/text-formatting)
        idempotency_key: Уникальный ключ запроса в формате UUID v4
        link: Ссылка на сообщение в чате или пост в канале. Ссылки на комментарии к постам в каналах не поддержаны
        notify: Для каналов всегда отправляйте запрос с `notify = true` или без этого поля. Отключить push-уведомления в каналах нельзя
            В групповых чатах и диалогах, если `notify = true` или поле отсутствует, уведомление отобразится пользователю
            При `notify = false` отображение push-уведомлений зависит от платформы:
            - **Десктоп-клиент и веб-приложение на iOS**. В диалогах и групповых чатах при `notify = false` уведомления не отображаются
            - **Приложение на Android**. В диалогах при `notify = false` уведомления не отображаются. В групповых чатах при `notify = false` уведомления не отображаются, только если приложение МАХ свёрнуто или закрыто. Если приложение открыто, пользователь увидит уведомление
            - **Веб-приложение**. Управление отображением уведомлений с помощью параметра `notify` не поддержано
        scheduled_at: Запланированное время отправки в миллисекундах Unix. Укажите время в будущем, не позднее 365 дней с момента создания сообщения
        text: Текст сообщения, до 4000 символов
        user_id: Если вы хотите отправить отложенное сообщение пользователю, укажите ID этого пользователя

    Источник: https://dev.max.ru/docs-api/methods/POST/scheduled-messages
    """

    __url__ = "scheduled-messages"
    __method__ = "post"

    idempotency_key: Header[Omittable[str]] = Omitted()
    """Уникальный ключ запроса в формате UUID v4"""

    chat_id: Query[Omittable[int]] = Omitted()
    """Если отложенное сообщение отправляется в чат или канал, укажите ID этого чата или канала. Как получить ID - [в разделе «Получение chat_id»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)"""
    disable_link_preview: Query[Omittable[bool]] = Omitted()
    """Если `true`, сервер не будет генерировать превью для ссылок в тексте сообщения или поста"""
    user_id: Query[Omittable[int]] = Omitted()
    """Если вы хотите отправить отложенное сообщение пользователю, укажите ID этого пользователя"""

    scheduled_at: Body[datetime]
    """Запланированное время отправки в миллисекундах Unix. Укажите время в будущем, не позднее 365 дней с момента создания сообщения"""
    attachments: Body[list[AttachmentsRequests | Attachments] | None] = None
    """Вложения отложенного сообщения"""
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
