import logging
import os
from typing import TYPE_CHECKING

from maxo import Bot, Dispatcher

if TYPE_CHECKING or __package__:
    from .handlers import echo_router, start_router
else:
    from handlers import echo_router, start_router


def main() -> None:
    logging.basicConfig(level=logging.INFO)

    token = os.environ.get("TOKEN") or os.environ.get("BOT_TOKEN")
    if not token:
        raise RuntimeError("Задайте TOKEN или BOT_TOKEN в окружении")

    bot = Bot(token)
    dp = Dispatcher()
    dp.include(start_router, echo_router)
    dp.run_polling(bot)


if __name__ == "__main__":
    main()
