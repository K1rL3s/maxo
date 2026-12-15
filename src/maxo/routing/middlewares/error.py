import contextlib
from typing import Any

from maxo.errors import AttributeIsEmptyError
from maxo.routing.ctx import Ctx
from maxo.routing.events import ErrorEvent, MaxoUpdate
from maxo.routing.interfaces.middleware import BaseMiddleware, NextMiddleware
from maxo.routing.interfaces.router import BaseRouter
from maxo.routing.sentinels import UNHANDLED, CancelHandler, SkipHandler
from maxo.types.base import FacadeMaxoType


class ErrorMiddleware(BaseMiddleware[Any]):
    __slots__ = ("_router",)

    def __init__(self, router: BaseRouter) -> None:
        self._router = router

    async def __call__(self, update: Any, ctx: Ctx, next: NextMiddleware[Any]) -> Any:
        try:
            return await next(ctx)
        except (SkipHandler, CancelHandler):  # pragma: no cover
            raise
        except Exception as exception:
            bot = ctx.get("bot")
            if bot is None:
                event = update.update if isinstance(update, MaxoUpdate) else update
                if isinstance(event, FacadeMaxoType):
                    with contextlib.suppress(AttributeIsEmptyError):
                        bot = event.bot
            exception_event = ErrorEvent(
                exception=exception,
                update=update,
            ).as_(bot)
            new_ctx = Ctx(dict(ctx))
            new_ctx["update"] = exception_event
            result = await self._router.trigger(new_ctx)
            if result is UNHANDLED:
                raise
            return result
