from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.dispatcher.middlewares.user_context import EVENT_CONTEXT_KEY, EventContext
from aiogram.enums import ChatType
from aiogram.types import TelegramObject, Update

from ..ids import TgId
from ..user_repo import ExternalType, UserRepo


class CurrentUserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user_repo: UserRepo = data["user_repo"]
        event_context: EventContext = data[EVENT_CONTEXT_KEY]

        if (
            event_context.chat is None
            or event_context.chat.type != ChatType.PRIVATE
            or event_context.user_id is None
        ):
            if isinstance(event, Update) and event.callback_query:
                await event.callback_query.answer()
            return None

        data["shared_id"] = await user_repo.get_or_create_shared_id(
            external_id=TgId(event_context.user_id),
            external_type=ExternalType.TG,
        )
        return await handler(event, data)
