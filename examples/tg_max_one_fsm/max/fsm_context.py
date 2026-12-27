from typing import Any

from maxo.fsm.context import FSMContext
from maxo.fsm.key_builder import StorageKey
from maxo.fsm.storages.base import BaseEventIsolation, BaseStorage
from maxo.routing.ctx import Ctx
from maxo.routing.events import MaxoUpdate
from maxo.routing.interfaces.middleware import BaseMiddleware, NextMiddleware
from maxo.routing.middlewares.fsm_context import (
    FSM_CONTEXT_KEY,
    FSM_CONTEXT_STATE_KEY,
    FSM_STORAGE_KEY,
    RAW_STATE_KEY,
)

from ..ids import SharedId


class SharedFSMContextMiddleware(BaseMiddleware[MaxoUpdate[Any]]):
    __slots__ = ("_events_isolation", "_storage")

    def __init__(
        self,
        storage: BaseStorage,
        events_isolation: BaseEventIsolation,
    ) -> None:
        self._storage = storage
        self._events_isolation = events_isolation

    async def __call__(
        self,
        update: MaxoUpdate[Any],
        ctx: Ctx,
        next: NextMiddleware[MaxoUpdate[Any]],
    ) -> Any:
        ctx[FSM_STORAGE_KEY] = self._storage

        shared_id: SharedId = ctx["shared_id"]
        storage_key = StorageKey(bot_id=0, chat_id=shared_id, user_id=shared_id)
        async with self._events_isolation.lock(key=storage_key):
            fsm_context = FSMContext(key=storage_key, storage=self._storage)
            ctx[FSM_CONTEXT_KEY] = fsm_context
            ctx[FSM_CONTEXT_STATE_KEY] = fsm_context
            ctx[RAW_STATE_KEY] = await fsm_context.get_state()

            return await next(ctx)
