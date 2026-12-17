from abc import abstractmethod
from datetime import datetime
from typing import TYPE_CHECKING

from maxo.enums import ChatType, TextFormat
from maxo.omit import Omittable, Omitted
from maxo.types.attachments import Attachments, AttachmentsRequests
from maxo.types.facades.chat import ChatMethodsFacade
from maxo.types.new_message_link import NewMessageLink
from maxo.types.simple_query_result import SimpleQueryResult

if TYPE_CHECKING:
    from maxo.types.scheduled_message import ScheduledMessage


class ScheduledMessageMethodsFacade(ChatMethodsFacade):
    __slots__ = ()

    if TYPE_CHECKING:

        @property
        @abstractmethod
        def message(self) -> "ScheduledMessage":
            raise NotImplementedError

    @property
    def chat_id(self) -> int:
        return self.message.recipient.unsafe_chat_id

    async def get_scheduled_message_by_id(self) -> "ScheduledMessage":
        return await self.bot.get_scheduled_message_by_id(
            message_id=self.message.unsafe_body.mid,
        )

    async def delete_scheduled_message(self) -> SimpleQueryResult:
        return await self.bot.delete_scheduled_message(
            message_id=self.message.unsafe_body.mid,
        )

    async def edit_scheduled_message(
        self,
        *,
        scheduled_at: datetime,
        text: str | None = None,
        attachments: list[AttachmentsRequests | Attachments] | None = None,
        link: NewMessageLink | None = None,
        notify: Omittable[bool] = Omitted(),
        format: Omittable[TextFormat | None] = Omitted(),
    ) -> "ScheduledMessage":
        return await self.bot.edit_scheduled_message(
            message_id=self.message.unsafe_body.mid,
            scheduled_at=scheduled_at,
            text=text,
            attachments=attachments,
            link=link,
            notify=notify,
            format=format,
        )

    def _scheduled_message_target(self) -> tuple[Omittable[int], Omittable[int]]:
        recipient = self.message.recipient
        if recipient.chat_type is ChatType.DIALOG and recipient.user_id is not None:
            return Omitted(), recipient.user_id
        return super()._scheduled_message_target()
