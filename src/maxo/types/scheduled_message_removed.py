from maxo.enums.update_type import UpdateType
from maxo.types.base import MaxUpdate
from maxo.types.facades.chat import ChatMethodsFacade


class ScheduledMessageRemoved(MaxUpdate, ChatMethodsFacade):
    """
    Удалено отложенное сообщение или пост

    Args:
        chat_id: ID чата или канала, где сообщение было удалено. Как получить ID - [в разделе «Получение chat_id»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)
        message_id: ID удалённого сообщения или поста
        type:
        user_id: Пользователь, удаливший сообщение или пост
    """

    type = UpdateType.SCHEDULED_MESSAGE_REMOVED

    chat_id: int
    """ID чата или канала, где сообщение было удалено. Как получить ID - [в разделе «Получение chat_id»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)"""
    message_id: str
    """ID удалённого сообщения или поста"""
    user_id: int
    """Пользователь, удаливший сообщение или пост"""
