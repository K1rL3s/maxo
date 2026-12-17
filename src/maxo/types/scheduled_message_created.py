from maxo.enums.update_type import UpdateType
from maxo.errors import AttributeIsEmptyError
from maxo.omit import Omittable, Omitted, is_defined
from maxo.types.base import MaxUpdate
from maxo.types.facades.scheduled_message import ScheduledMessageMethodsFacade
from maxo.types.scheduled_message import ScheduledMessage


class ScheduledMessageCreated(MaxUpdate, ScheduledMessageMethodsFacade):
    """
    Создано отложенное сообщение или пост

    Args:
        message: Создано отложенное сообщение или пост
        type:
        user_locale: Текущий язык пользователя в формате IETF BCP 47. Доступно только в диалогах
    """

    type = UpdateType.SCHEDULED_MESSAGE_CREATED

    message: ScheduledMessage
    """Создано отложенное сообщение или пост"""

    user_locale: Omittable[str | None] = Omitted()
    """Текущий язык пользователя в формате IETF BCP 47. Доступно только в диалогах"""

    @property
    def unsafe_user_locale(self) -> str:
        if is_defined(self.user_locale):
            return self.user_locale

        raise AttributeIsEmptyError(
            obj=self,
            attr="user_locale",
        )
