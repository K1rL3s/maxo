from typing import Any

from maxo import Ctx
from maxo.enums import ChatType
from maxo.routing.events import MaxoUpdate
from maxo.routing.interfaces import BaseMiddleware, NextMiddleware
from maxo.routing.middlewares.update_context import UPDATE_CONTEXT_KEY, UpdateContext
from maxo.types import MessageCallback

from ..ids import MaxId
from ..user_repo import ExternalType, UserRepo


class CurrentUserMiddleware(BaseMiddleware[MaxoUpdate[Any]]):
    async def __call__(
        self,
        update: MaxoUpdate[Any],
        ctx: Ctx,
        next: NextMiddleware[MaxoUpdate[Any]],
    ) -> Any:
        user_repo: UserRepo = ctx["user_repo"]
        update_context: UpdateContext = ctx[UPDATE_CONTEXT_KEY]

        if (
            update_context.chat_type != ChatType.DIALOG
            or update_context.user_id is None
        ):
            if isinstance(update.update, MessageCallback):
                await update.update.callback_answer()
            return None

        ctx["shared_id"] = await user_repo.get_or_create_shared_id(
            external_id=MaxId(update_context.user_id),
            external_type=ExternalType.MAX,
        )
        return await next(ctx)
