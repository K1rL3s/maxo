from abc import abstractmethod
from collections.abc import Sequence
from typing import TYPE_CHECKING, cast

from maxo import types
from maxo.enums import ChatType, MessageLinkType, TextFormat
from maxo.errors import AttributeIsEmptyError
from maxo.omit import Omittable, Omitted, is_defined
from maxo.types.attachments import Attachments, AttachmentsRequests
from maxo.types.buttons import InlineButtons
from maxo.types.facades.attachments import MediaInput
from maxo.types.facades.chat import ChatMethodsFacade
from maxo.types.new_message_link import NewMessageLink
from maxo.types.simple_query_result import SimpleQueryResult
from maxo.utils.helpers.calculating import calculate_chat_id_and_user_id

if TYPE_CHECKING:
    from maxo.types.message import Message


class MessageMethodsFacade(ChatMethodsFacade):
    __slots__ = ()

    if TYPE_CHECKING:

        @property
        @abstractmethod
        def message(self) -> "Message | None":
            raise NotImplementedError

    else:
        message: "Message | None"

    @property
    def unsafe_message(self) -> "Message":
        """
        Сообщение апдейта. Кидает ошибку, если сообщения нет.

        Сообщения может не быть только у `MessageCallback`: MAX присылает
        `null`, если исходное сообщение удалили до получения колбэка.
        """
        if is_defined(self.message):
            return self.message

        raise AttributeIsEmptyError(
            obj=self,
            attr="message",
        )

    @property
    def chat_id(self) -> int:
        return self.unsafe_message.recipient.unsafe_chat_id

    async def delete_message(self) -> SimpleQueryResult:
        message = self.unsafe_message
        if message is not self:
            return await message.as_(self.bot).delete_message()

        message_id = message.body.mid
        return await self.bot.delete_message(message_id=message_id)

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
        message = self.unsafe_message
        if message is not self:
            return await message.as_(self.bot).send_message(
                text=text,
                link=link,
                notify=notify,
                format=format,
                disable_link_preview=disable_link_preview,
                keyboard=keyboard,
                media=media,
                attachments=attachments,
            )

        recipient = message.recipient
        sender = message.sender
        chat_id, user_id = calculate_chat_id_and_user_id(
            chat_id=recipient.chat_id,
            user_id=sender.user_id if is_defined(sender) else None,
            chat_type=recipient.chat_type,
        )

        attachments = await self.build_attachments(
            base=attachments or [],
            keyboard=keyboard,
            files=media,
        )

        result = await self.bot.send_message(
            chat_id=chat_id,
            user_id=user_id,
            text=text,
            attachments=cast(list[AttachmentsRequests | Attachments], attachments),
            link=link,
            notify=notify,
            format=format,
            disable_link_preview=disable_link_preview,
        )
        return result.message

    answer = send_message

    async def reply(
        self,
        text: str | None = None,
        notify: Omittable[bool] = True,
        format: Omittable[TextFormat | None] = Omitted(),
        disable_link_preview: Omittable[bool] = Omitted(),
        keyboard: Sequence[Sequence[InlineButtons]] | None = None,
        media: Sequence[MediaInput] | None = None,
        attachments: Sequence[AttachmentsRequests] | None = None,
    ) -> "Message":
        link = self._make_new_message_link(type=MessageLinkType.REPLY)
        return await self.send_message(
            text=text,
            link=link,
            notify=notify,
            format=format,
            disable_link_preview=disable_link_preview,
            keyboard=keyboard,
            media=media,
            attachments=attachments,
        )

    async def answer_text(
        self,
        text: str,
        keyboard: Sequence[Sequence[InlineButtons]] | None = None,
        notify: Omittable[bool] = True,
        format: Omittable[TextFormat | None] = Omitted(),
        disable_link_preview: Omittable[bool] = Omitted(),
    ) -> "Message":
        return await self.send_message(
            text=text,
            notify=notify,
            format=format,
            keyboard=keyboard,
            disable_link_preview=disable_link_preview,
        )

    async def reply_text(
        self,
        text: str,
        keyboard: Sequence[Sequence[InlineButtons]] | None = None,
        notify: Omittable[bool] = True,
        format: Omittable[TextFormat | None] = Omitted(),
        disable_link_preview: Omittable[bool] = Omitted(),
    ) -> "Message":
        return await self.send_message(
            text=text,
            notify=notify,
            format=format,
            keyboard=keyboard,
            disable_link_preview=disable_link_preview,
            link=self._make_new_message_link(MessageLinkType.REPLY),
        )

    async def send_media(
        self,
        media: MediaInput | Sequence[MediaInput],
        text: str | None = None,
        keyboard: Sequence[Sequence[InlineButtons]] | None = None,
        notify: Omittable[bool] = True,
        format: Omittable[TextFormat | None] = Omitted(),
        link: NewMessageLink | None = None,
        disable_link_preview: Omittable[bool] = Omitted(),
    ) -> "Message":
        if not isinstance(media, Sequence):
            media = (media,)

        return await self.send_message(
            text=text,
            media=media,
            notify=notify,
            format=format,
            keyboard=keyboard,
            disable_link_preview=disable_link_preview,
            link=link,
        )

    async def edit_message(
        self,
        text: str | None = None,
        keyboard: Sequence[Sequence[InlineButtons]] | None = None,
        media: Sequence[MediaInput] | None = None,
        link: NewMessageLink | None = None,
        notify: bool = True,
        format: Omittable[TextFormat | None] = Omitted(),
        attachments: Sequence[AttachmentsRequests] | None = None,
    ) -> SimpleQueryResult:
        message = self.unsafe_message
        if message is not self:
            return await message.as_(self.bot).edit_message(
                text=text,
                keyboard=keyboard,
                media=media,
                link=link,
                notify=notify,
                format=format,
                attachments=attachments,
            )

        message_id = message.body.mid

        if text is None:
            text = message.body.text

        if attachments is None and keyboard is None and media is None:
            # Для случая, когда не надо редачить аттачменты
            prepared_attachments = None
        else:
            prepared_attachments = await self.build_attachments(
                base=attachments or [],
                keyboard=keyboard,
                files=media,
            )

        return await self.bot.edit_message(
            message_id=message_id,
            text=text,
            attachments=cast(
                list[AttachmentsRequests | Attachments] | None,
                prepared_attachments,
            ),
            link=link,
            notify=notify,
            format=format,
        )

    def _make_new_message_link(self, type: MessageLinkType) -> NewMessageLink:
        return NewMessageLink(
            type=type,
            mid=self.unsafe_message.body.mid,
        )

    async def get_message_by_id(self, message_id: str) -> "Message":
        message = self.unsafe_message
        if message is not self:
            return await message.as_(self.bot).get_message_by_id(message_id)

        return await self.bot.get_message_by_id(message_id=message_id)

    def _scheduled_message_target(self) -> tuple[Omittable[int], Omittable[int]]:
        message = self.unsafe_message
        recipient = message.recipient
        if isinstance(message, types.CommentMessage) or recipient.post_id is not None:
            raise ValueError("MAX не поддерживает отложенные комментарии")
        if recipient.chat_type is ChatType.DIALOG:
            sender = message.sender
            if is_defined(sender) and not sender.is_bot:
                return Omitted(), sender.user_id
            if recipient.user_id is not None:
                return Omitted(), recipient.user_id
        return super()._scheduled_message_target()
