from collections.abc import Awaitable, Callable
from typing import Any

from aiogram.dispatcher.middlewares.base import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import BaseEventIsolation, BaseStorage, StorageKey
from aiogram.types import TelegramObject

from ..ids import SharedId


class SharedFSMContextMiddleware(BaseMiddleware):
    def __init__(
        self,
        storage: BaseStorage,
        events_isolation: BaseEventIsolation,
    ) -> None:
        self.storage = storage
        self.events_isolation = events_isolation

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["fsm_storage"] = self.storage

        shared_id: SharedId = data["shared_id"]
        key = StorageKey(bot_id=0, chat_id=shared_id, user_id=shared_id)
        context = FSMContext(storage=self.storage, key=key)
        async with self.events_isolation.lock(key=key):
            data.update({"state": context, "raw_state": await context.get_state()})
            return await handler(event, data)
