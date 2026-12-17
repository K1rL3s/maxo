from abc import abstractmethod
from collections.abc import Sequence
from datetime import datetime
from typing import TYPE_CHECKING, cast

from maxo.enums import TextFormat, UpdateType
from maxo.omit import Omittable, Omitted
from maxo.types.attachments import Attachments, AttachmentsRequests
from maxo.types.base import MaxUpdate
from maxo.types.buttons import InlineButtons
from maxo.types.chat_members_list import ChatMembersList
from maxo.types.facades.attachments import AttachmentsFacade, MediaInput
from maxo.types.new_message_link import NewMessageLink
from maxo.types.simple_query_result import SimpleQueryResult

if TYPE_CHECKING:
    from maxo.types.chat import Chat
    from maxo.types.message import Message
    from maxo.types.message_list import MessageList
    from maxo.types.scheduled_message import ScheduledMessage
    from maxo.types.scheduled_message_list import ScheduledMessageList


class ChatMethodsFacade(AttachmentsFacade):
    __slots__ = ()

    @property
    @abstractmethod
    def chat_id(self) -> int:
        raise NotImplementedError

    async def send_message(
        self,
        text: str | None = None,
        link: NewMessageLink | None = None,
        notify: Omittable[bool] = True,
        format: Omittable[TextFormat | None] = Omitted(),
        disable_link_preview: Omittable[bool] = Omitted(),
        keyboard: Sequence[Sequence[InlineButtons]] | None = None,
        media: Sequence[MediaInput] | None = None,
        attachments: Sequence[AttachmentsRequests] | None = None,
    ) -> "Message":
        prepared_attachments = await self.build_attachments(
            base=attachments or [],
            keyboard=keyboard,
            files=media,
        )

        result = await self.bot.send_message(
            chat_id=self.chat_id,
            text=text,
            attachments=cast(
                list[AttachmentsRequests | Attachments],
                prepared_attachments,
            ),
            link=link,
            notify=notify,
            format=format,
            disable_link_preview=disable_link_preview,
        )
        return result.message

    async def get_chat(self) -> "Chat":
        return await self.bot.get_chat(chat_id=self.chat_id)

    async def get_members(
        self,
        count: Omittable[int] = Omitted(),
        marker: Omittable[int] = Omitted(),
        user_ids: Omittable[list[int] | None] = Omitted(),
    ) -> ChatMembersList:
        return await self.bot.get_members(
            chat_id=self.chat_id,
            count=count,
            marker=marker,
            user_ids=user_ids,
        )

    async def leave_chat(self) -> SimpleQueryResult:
        return await self.bot.leave_chat(chat_id=self.chat_id)

    async def get_messages(
        self,
        count: Omittable[int] = Omitted(),
        from_: Omittable[datetime] = Omitted(),
        message_ids: Omittable[list[str] | None] = Omitted(),
        to: Omittable[datetime] = Omitted(),
        after: Omittable[datetime] = Omitted(),
        before: Omittable[datetime] = Omitted(),
    ) -> "MessageList":
        return await self.bot.get_messages(
            after=after,
            before=before,
            chat_id=self.chat_id,
            count=count,
            from_=from_,
            message_ids=message_ids,
            to=to,
        )

    async def send_scheduled_message(
        self,
        *,
        scheduled_at: datetime,
        idempotency_key: Omittable[str] = Omitted(),
        text: str | None = None,
        attachments: list[AttachmentsRequests | Attachments] | None = None,
        link: NewMessageLink | None = None,
        notify: Omittable[bool] = Omitted(),
        format: Omittable[TextFormat | None] = Omitted(),
        disable_link_preview: Omittable[bool] = Omitted(),
    ) -> "ScheduledMessage":
        chat_id, user_id = self._scheduled_message_target()
        result = await self.bot.send_scheduled_message(
            chat_id=chat_id,
            user_id=user_id,
            scheduled_at=scheduled_at,
            idempotency_key=idempotency_key,
            text=text,
            attachments=attachments,
            link=link,
            notify=notify,
            format=format,
            disable_link_preview=disable_link_preview,
        )
        return result.message

    async def get_scheduled_messages(
        self,
        *,
        count: Omittable[int] = Omitted(),
        after: Omittable[datetime] = Omitted(),
        before: Omittable[datetime] = Omitted(),
    ) -> "ScheduledMessageList":
        return await self.bot.get_scheduled_messages(
            chat_id=self.chat_id,
            count=count,
            after=after,
            before=before,
        )

    def _scheduled_message_target(self) -> tuple[Omittable[int], Omittable[int]]:
        if isinstance(self, MaxUpdate) and self.type is UpdateType.COMMENT_REMOVED:
            raise ValueError("MAX не поддерживает отложенные комментарии")
        return self.chat_id, Omitted()
