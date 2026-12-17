from maxo.enums.update_type import UpdateType
from maxo.errors import AttributeIsEmptyError
from maxo.omit import Omittable, Omitted, is_defined
from maxo.types.base import MaxUpdate
from maxo.types.facades.chat import ChatMethodsFacade
from maxo.types.user import User


class BotRemovedFromChat(MaxUpdate, ChatMethodsFacade):
    """
    Вы получите это событие, как только бот будет удалён из чата

    Args:
        chat_id: ID чата, откуда был удалён бот. Как получить ID - [на странице «Получение ID чата или канала»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)
        is_channel: Указывает, что бот удалён из канала, а не из чата
        type:
        user: Пользователь, удаливший бота из чата. Для каналов поле не возвращается
    """

    type = UpdateType.BOT_REMOVED

    chat_id: int
    """ID чата, откуда был удалён бот. Как получить ID - [на странице «Получение ID чата или канала»](https://dev.max.ru/docs-api/use-cases/getting-chat-id)"""
    is_channel: bool
    """Указывает, что бот удалён из канала, а не из чата"""

    user: Omittable[User] = Omitted()
    """Пользователь, удаливший бота из чата. Для каналов поле не возвращается"""

    @property
    def unsafe_user(self) -> User:
        if is_defined(self.user):
            return self.user

        raise AttributeIsEmptyError(
            obj=self,
            attr="user",
        )
