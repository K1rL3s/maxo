from typing import TYPE_CHECKING

from maxo._internal.limits import validate_attachments, validate_text
from maxo.omit import Omittable, Omitted, is_not_defined, is_omitted
from maxo.types.facades.subscription import SubscriptionMethodsFacade
from maxo.types.new_message_body import NewMessageBody
from maxo.types.simple_query_result import SimpleQueryResult

if TYPE_CHECKING:
    from maxo.types.callback import Callback


class CallbackMethodsFacade(SubscriptionMethodsFacade):
    __slots__ = ()

    if TYPE_CHECKING:
        # Type-only, see `BotMethodsFacade`.
        @property
        def callback(self) -> Callback: ...

    async def callback_answer(
        self,
        notification: Omittable[str | None] = Omitted(),
        text: Omittable[str | None] = Omitted(),  # Подражание aiogram
        message: NewMessageBody | None = None,
        disable_link_preview: Omittable[bool] = Omitted(),
    ) -> SimpleQueryResult:
        """
        Ответ на колбэк.

        Args:
            notification: Заполните это, если хотите просто отправить
                          одноразовое уведомление пользователю.
            text: Алиас для notification, подражание aiogram.
                  Используется notification или он, преимущество у notification.
            message: Заполните это, если хотите изменить текущее сообщение.
                     Без message и уведомления уходит notification="":
                     MAX отклоняет ответ, в котором нет ни того, ни другого
            disable_link_preview: Если `true`, сервер не будет генерировать
                превью для ссылок в тексте сообщения или поста

        """
        if message is not None:
            validate_text(message.text)
            validate_attachments(message.attachments or ())
        if is_omitted(notification):
            notification = text
        if message is None and is_not_defined(notification):
            notification = ""
        return await self.bot.answer_on_callback(
            callback_id=self.callback.callback_id,
            notification=notification,
            message=message,
            disable_link_preview=disable_link_preview,
        )

    answer = callback_answer  # Подражание aiogram
