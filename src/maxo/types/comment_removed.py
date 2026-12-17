from maxo.enums.update_type import UpdateType
from maxo.errors import AttributeIsEmptyError
from maxo.omit import Omittable, Omitted, is_defined
from maxo.types.base import MaxUpdate
from maxo.types.facades.chat import ChatMethodsFacade


class CommentRemoved(MaxUpdate, ChatMethodsFacade):
    """
    Вы получите это событие, как только комментарий будет удалён

    Args:
        chat_id: ID чата, где комментарий был удалён
        message_id: ID удалённого комментария
        post_id: Идентификатор поста в канале
        type:
        user_id: ID пользователя, удалившего комментарий. Поле может отсутствовать, если комментарий написан от имени канала
    """

    type = UpdateType.COMMENT_REMOVED

    chat_id: int
    """ID чата, где комментарий был удалён"""
    message_id: str
    """ID удалённого комментария"""

    post_id: str | None = None
    """Идентификатор поста в канале"""

    user_id: Omittable[int | None] = Omitted()
    """ID пользователя, удалившего комментарий. Поле может отсутствовать, если комментарий написан от имени канала"""

    @property
    def unsafe_post_id(self) -> str:
        if is_defined(self.post_id):
            return self.post_id

        raise AttributeIsEmptyError(
            obj=self,
            attr="post_id",
        )

    @property
    def unsafe_user_id(self) -> int:
        if is_defined(self.user_id):
            return self.user_id

        raise AttributeIsEmptyError(
            obj=self,
            attr="user_id",
        )
