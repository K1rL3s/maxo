import logging
import os

from maxo import Bot, Dispatcher
from maxo.errors import MaxoError
from maxo.routing.events import ErrorEvent
from maxo.routing.filters import Command, CommandObject, ExceptionTypeFilter
from maxo.types import MessageCreated

logger = logging.getLogger(__name__)
dp = Dispatcher()


class InvalidAge(MaxoError):
    message: str


class InvalidName(ValueError):
    pass


@dp.error(ExceptionTypeFilter(InvalidAge))
async def handle_invalid_age_exception(
    event: ErrorEvent[InvalidAge, MessageCreated],
) -> None:
    await event.event.answer_text(event.error.message)


@dp.error()
async def handle_invalid_exceptions(
    event: ErrorEvent[Exception, MessageCreated],
) -> None:
    logger.error("Ошибка обработки сообщения", exc_info=event.error)
    await event.event.answer_text("Не удалось выполнить команду. Проверь аргументы.")


@dp.message_created(Command("age"))
async def handle_set_age(message: MessageCreated, command: CommandObject) -> None:
    age = (command.args or "").strip()
    if not age:
        raise InvalidAge("Укажи возраст после команды, например /age 20")
    if not age.isdecimal():
        raise InvalidAge("Возраст должен быть числом")
    await message.reply_text(text=f"Твой возраст: {int(age)}")


@dp.message_created(Command("name"))
async def handle_set_name(message: MessageCreated, command: CommandObject) -> None:
    name = (command.args or "").strip()
    if not name:
        raise InvalidName("Укажи имя после команды, например /name Анна")
    await message.reply_text(text=f"Тебя зовут {name}")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=os.environ["TOKEN"])
    dp.run_polling(bot)


if __name__ == "__main__":
    main()
