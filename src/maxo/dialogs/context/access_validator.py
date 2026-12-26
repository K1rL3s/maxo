from maxo.dialogs import ChatEvent
from maxo.dialogs.api.entities import Context, Stack
from maxo.dialogs.api.protocols import StackAccessValidator
from maxo.enums import ChatType
from maxo.routing.ctx import Ctx
from maxo.routing.middlewares.update_context import (
    EVENT_FROM_USER_KEY,
    UPDATE_CONTEXT_KEY,
)


class DefaultAccessValidator(StackAccessValidator):
    async def is_allowed(
        self,
        stack: Stack,
        context: Context | None,
        event: ChatEvent,
        ctx: Ctx,
    ) -> bool:
        access_settings = context.access_settings if context else stack.access_settings

        if not access_settings:
            return True
        update_context = ctx.get(UPDATE_CONTEXT_KEY)
        if update_context is not None and update_context.chat_type is ChatType.DIALOG:
            return True
        if access_settings.user_ids:
            user = ctx.get(EVENT_FROM_USER_KEY)
            if user is not None:
                user_id = user.id
            else:
                user_id = update_context.user_id if update_context is not None else None
            if user_id not in access_settings.user_ids:
                return False
        return True
