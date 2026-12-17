from maxo.enums.update_type import UpdateType
from maxo.errors import AttributeIsEmptyError
from maxo.omit import is_defined
from maxo.types.base import MaxUpdate
from maxo.types.facades.chat import ChatMethodsFacade


class ScheduledMessageFailed(MaxUpdate, ChatMethodsFacade):
    """
    Не удалось отправить отложенное сообщение или пост

    Args:
        chat_id: ID чата или канала, в котором отложенное сообщение не удалось отправить. Как получить ID - [в разделе «Получение chat_id»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)
        message_id: ID отложенного сообщения или поста, который не удалось отправить
        reason: Причина ошибки. Код 1 означает, что исчерпан лимит попыток отправки
        type:
        user_id: ID пользователя, создавшего отложенное сообщение или пост, который не удалось отправить
    """

    type = UpdateType.SCHEDULED_MESSAGE_FAILED

    chat_id: int
    """ID чата или канала, в котором отложенное сообщение не удалось отправить. Как получить ID - [в разделе «Получение chat_id»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)"""
    message_id: str
    """ID отложенного сообщения или поста, который не удалось отправить"""
    user_id: int
    """ID пользователя, создавшего отложенное сообщение или пост, который не удалось отправить"""

    reason: int | None = None
    """Причина ошибки. Код 1 означает, что исчерпан лимит попыток отправки"""

    @property
    def unsafe_reason(self) -> int:
        if is_defined(self.reason):
            return self.reason

        raise AttributeIsEmptyError(
            obj=self,
            attr="reason",
        )
