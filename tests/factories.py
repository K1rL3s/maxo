from datetime import datetime
from typing import Any

from maxo import Bot, Ctx
from maxo.omit import Omittable, Omitted
from maxo.routing.flags import HANDLER_KEY
from maxo.routing.handlers.update import UpdateHandler
from maxo.types import BotInfo, User
from maxo.types.base import BaseUpdate
from tests.constants import BOT_ID, NOW, TOKEN


def make_bot(token: str = TOKEN, **kwargs: Any) -> Bot:
    return Bot(token=token, warming_up=False, **kwargs)


def make_bot_info(
    user_id: int = BOT_ID,
    username: str = "testbot",
    first_name: str = "Test",
) -> BotInfo:
    return BotInfo(
        user_id=user_id,
        is_bot=True,
        first_name=first_name,
        username=username,
        last_activity_time=NOW,
    )


def make_user(
    user_id: int = 1,
    first_name: str = "Test",
    is_bot: bool = False,
    last_name: Omittable[str | None] = Omitted(),
    name: Omittable[str | None] = Omitted(),
    username: str | None = None,
    last_activity_time: Omittable[datetime | None] = NOW,
) -> User:
    """Канонический конструктор `User` для тестов.

    Раньше один и тот же `User(...)` собирался заново в пяти файлах
    (`tests/maxo/types/conftest.py`, `tests/maxo/routing/test_update_context_middleware.py`,
    `tests/maxo/utils/test_chat_action.py`, `tests/maxo_dialog/test_utils.py`,
    `tests/maxo_dialog/conftest.py`), слегка расходясь в наборе полей - правка
    модели `User` требовала находить и чинить все пять. Модули, которым нужны
    свои дефолты (например `first_name="Alice"`), оборачивают эту функцию
    локально вместо повторного вызова `User(...)`.
    """
    return User(
        user_id=user_id,
        first_name=first_name,
        is_bot=is_bot,
        last_name=last_name,
        name=name,
        username=username,
        last_activity_time=last_activity_time,
    )


async def _stub_handler(update: BaseUpdate) -> None:
    pass


def make_flagged_handler(**flags: Any) -> UpdateHandler[Any, None]:
    return UpdateHandler(_stub_handler, flags=flags)


def make_flagged_ctx(**flags: Any) -> Ctx:
    return Ctx({HANDLER_KEY: make_flagged_handler(**flags)})
