import asyncio
import json
import pathlib
from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import asynccontextmanager
from types import TracebackType
from typing import Any, BinaryIO, Self, TypeVar

from adaptix import Retort
from aiohttp import ClientTimeout
from unihttp.bind_method import bind_method
from unihttp.clients.base import BaseAsyncClient
from unihttp.method import BaseMethod, ResponseType
from unihttp.middlewares import AsyncMiddleware

from maxo import loggers
from maxo.bot.api_client import MaxApiClient
from maxo.bot.defaults import BotDefaults
from maxo.bot.methods import (  # type: ignore[deprecated]
    AddMembers,
    AnswerOnCallback,
    DeleteAdmins,
    DeleteChat,
    DeleteComment,
    DeleteMessage,
    DeleteScheduledMessage,
    EditBotInfo,
    EditChat,
    EditComment,
    EditMessage,
    EditMyCommands,
    EditScheduledMessage,
    GetAdmins,
    GetChat,
    GetChatByLink,
    GetChats,
    GetCommentById,
    GetComments,
    GetMembers,
    GetMembership,
    GetMessageById,
    GetMessages,
    GetMyInfo,
    GetPinnedMessage,
    GetScheduledMessageById,
    GetScheduledMessages,
    GetSubscriptions,
    GetUpdates,
    GetUploadUrl,
    GetVideoAttachmentDetails,
    LeaveChat,
    PinMessage,
    RemoveMember,
    SendAction,
    SendComment,
    SendMessage,
    SendScheduledMessage,
    SetAdmins,
    Subscribe,
    UnpinMessage,
    Unsubscribe,
    UploadMedia,
)
from maxo.bot.methods.base import MaxoMethod
from maxo.bot.state import (
    BotState,
    ClosedBotState,
    ConnectingBotState,
    EmptyBotState,
    RunningBotState,
)
from maxo.bot.upload import UploadConfig
from maxo.errors import MaxBotApiError, UnsubscribeError
from maxo.serialization import create_retort_with_bot
from maxo.types import AttachmentPayload, ClearSubscriptionsResult, MaxoType
from maxo.types.upload_media_result import UploadMediaResult
from maxo.utils.upload_media import InputFile

_MethodResultT = TypeVar("_MethodResultT", bound=MaxoType)


class Bot(BaseAsyncClient):
    __slots__ = (
        "_defaults",
        "_json_dumps",
        "_json_loads",
        "_middleware",
        "_retort",
        "_state",
        "_token",
        "_upload_config",
        "_warming_up",
    )

    def __init__(
        self,
        token: str,
        *,
        defaults: BotDefaults | None = None,
        upload_config: UploadConfig | None = None,
        warming_up: bool = True,
        middleware: list[AsyncMiddleware] | None = None,
        json_dumps: Callable[[Any], str] = json.dumps,
        json_loads: Callable[[str | bytes | bytearray], Any] = json.loads,
    ) -> None:
        self._defaults = defaults or BotDefaults()
        self._token = token
        self._warming_up = warming_up
        self._middleware = middleware
        self._upload_config = (
            upload_config if upload_config is not None else UploadConfig()
        )
        self._json_dumps = json_dumps
        self._json_loads = json_loads

        self._retort = create_retort_with_bot(
            bot=self,
            defaults=self._defaults,
            warming_up=warming_up,
        )

        self._state: BotState = EmptyBotState()

    @property
    def state(self) -> BotState:
        return self._state

    @property
    def retort(self) -> Retort:
        return self._retort

    @property
    def defaults(self) -> BotDefaults:
        return self._defaults

    @property
    def upload_config(self) -> UploadConfig:
        return self._upload_config

    @property
    def token(self) -> str:
        return self._token

    @asynccontextmanager
    async def context(self, auto_close: bool = True) -> AsyncIterator[Self]:
        try:
            await self.start()
            yield self
        finally:
            if auto_close:
                await self.close()

    async def start(self) -> None:
        if self.state.started:
            return

        api_client = MaxApiClient(
            token=self._token,
            request_dumper=self._retort,
            response_loader=self._retort,
            middleware=self._middleware,
            upload_config=self._upload_config,
            json_dumps=self._json_dumps,
            json_loads=self._json_loads,
        )
        self._state = ConnectingBotState(api_client=api_client)

        info = await self.get_my_info()
        self._state = RunningBotState(info=info, api_client=api_client)

    async def close(self) -> None:
        if self.state.closed or not self.state.started:
            return

        await self.state.api_client.close()
        self._state = ClosedBotState()

    async def call_method(
        self,
        method: BaseMethod[ResponseType],
    ) -> ResponseType:
        return await self.state.api_client.call_method(method)

    async def silent_call_method(self, method: MaxoMethod[_MethodResultT]) -> None:
        try:
            await self.call_method(method)
        except MaxBotApiError as e:
            # Webhook-ответ не позволяет вернуть ошибку вызывающему коду.
            loggers.bot.error("Failed to make answer: %s: %s", e.__class__.__name__, e)

    async def __aenter__(self) -> Self:
        await self.start()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()

    async def download(
        self,
        url: str | AttachmentPayload,
        destination: BinaryIO | pathlib.Path | str | None = None,
        timeout: float | ClientTimeout = 30,
        chunk_size: int = 65536,
        seek: bool = True,
    ) -> BinaryIO | None:
        return await self.state.api_client.download(
            url=url,
            destination=destination,
            timeout=timeout,
            chunk_size=chunk_size,
            seek=seek,
        )

    async def upload_media_resumable(
        self,
        upload_url: str,
        file: InputFile,
        size: int | None = None,
    ) -> UploadMediaResult | None:
        """
        Загружает медиа по `upload_url` частями.

        `size` - заранее известный размер файла, чтобы не делать лишний `stat`.
        """
        return await self.state.api_client.upload_resumable(upload_url, file, size)

    # Bots

    edit_bot_info = bind_method(EditBotInfo)
    get_my_info = bind_method(GetMyInfo)
    edit_my_commands = bind_method(EditMyCommands)

    # Chats

    add_members = bind_method(AddMembers)
    delete_admins = bind_method(DeleteAdmins)
    delete_admin = delete_admins
    delete_chat = bind_method(DeleteChat)
    edit_chat = bind_method(EditChat)
    get_admins = bind_method(GetAdmins)
    get_chat = bind_method(GetChat)
    get_chat_by_link = bind_method(GetChatByLink)
    get_chats = bind_method(GetChats)
    get_members = bind_method(GetMembers)
    get_membership = bind_method(GetMembership)
    get_pinned_message = bind_method(GetPinnedMessage)
    leave_chat = bind_method(LeaveChat)
    pin_message = bind_method(PinMessage)
    remove_member = bind_method(RemoveMember)
    send_action = bind_method(SendAction)
    set_admins = bind_method(SetAdmins)
    unpin_message = bind_method(UnpinMessage)

    # Comments

    delete_comment = bind_method(DeleteComment)
    edit_comment = bind_method(EditComment)
    get_comment_by_id = bind_method(GetCommentById)
    get_comments = bind_method(GetComments)
    send_comment = bind_method(SendComment)

    # Messages

    answer_on_callback = bind_method(AnswerOnCallback)
    delete_message = bind_method(DeleteMessage)
    edit_message = bind_method(EditMessage)
    get_message_by_id = bind_method(GetMessageById)
    get_messages = bind_method(GetMessages)
    get_video_attachment_details = bind_method(GetVideoAttachmentDetails)
    send_message = bind_method(SendMessage)

    delete_scheduled_message = bind_method(DeleteScheduledMessage)
    edit_scheduled_message = bind_method(EditScheduledMessage)
    get_scheduled_message_by_id = bind_method(GetScheduledMessageById)
    get_scheduled_messages = bind_method(GetScheduledMessages)
    send_scheduled_message = bind_method(SendScheduledMessage)

    # Subscriptions

    get_subscriptions = bind_method(GetSubscriptions)
    get_updates = bind_method(GetUpdates)
    subscribe = bind_method(Subscribe)
    unsubscribe = bind_method(Unsubscribe)

    async def clear_subscriptions(
        self,
        active_urls: str | Iterable[str] | None = None,
    ) -> ClearSubscriptionsResult:
        """
        Удаляет все WebHook-подписки, кроме активных.

        Args:
            active_urls: URL подписок, которые нужно сохранить: одна строка или
                итерируемый набор строк. Одновременно может работать несколько
                подписок (бот, статистика и т.п.). Сравнение точное, поэтому
                URL должны совпадать с тем, что вернул `get_subscriptions`.
                Если не передан, удаляются все подписки.

        Returns:
            Удалённые и сохранённые подписки.

        Raises:
            BaseExceptionGroup: Если хотя бы одну подписку удалить не удалось.
                Все запросы при этом доводятся до конца, а в группу попадают
                ошибки по каждой неудачной попытке: обычные - обёрнутыми в
                `UnsubscribeError` с URL, `BaseException` - как есть. Если
                `BaseException` не было, группа сужается до `ExceptionGroup`.

        """
        if active_urls is None:
            urls_to_keep: frozenset[str] = frozenset()
        elif isinstance(active_urls, str):
            urls_to_keep = frozenset((active_urls,))
        else:
            urls_to_keep = frozenset(active_urls)

        subscriptions = (await self.get_subscriptions()).subscriptions
        to_remove = [
            subscription
            for subscription in subscriptions
            if subscription.url not in urls_to_keep
        ]
        kept = [
            subscription
            for subscription in subscriptions
            if subscription.url in urls_to_keep
        ]

        results = await asyncio.gather(
            *(self.unsubscribe(url=subscription.url) for subscription in to_remove),
            return_exceptions=True,
        )

        errors: list[BaseException] = []
        for subscription, result in zip(to_remove, results, strict=True):
            if not isinstance(result, BaseException):
                continue
            if not isinstance(result, Exception):
                errors.append(result)
                continue
            error = UnsubscribeError(url=subscription.url, error=result)
            error.__cause__ = result
            errors.append(error)

        if errors:
            raise BaseExceptionGroup("Не удалось удалить WebHook-подписки", errors)

        return ClearSubscriptionsResult(removed=to_remove, kept=kept)

    # Uploads

    get_upload_url = bind_method(GetUploadUrl)
    upload_media = bind_method(UploadMedia)
