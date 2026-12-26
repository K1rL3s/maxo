import logging
import os

from maxo import Bot, Dispatcher
from maxo.types import MessageCreated

dp = Dispatcher()


@dp.message_created()
async def echo_handler(update: MessageCreated) -> None:
    await update.answer_text(update.text or "Текста нет")


def main() -> None:
    logging.basicConfig(level=logging.DEBUG)
    bot = Bot(os.environ["TOKEN"])
    dp.run_polling(bot)


if __name__ == "__main__":
    main()
