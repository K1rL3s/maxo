import logging
import os
from collections.abc import MutableMapping
from typing import Any

from magic_filter import F

from maxo import Bot, Dispatcher
from maxo.fsm import FSMContext, State, StateFilter, StatesGroup
from maxo.integrations.magic_filter import MagicData, MagicFilter
from maxo.routing.filters import AndFilter, CommandStart
from maxo.types import MessageButton, MessageCreated
from maxo.utils.builders import KeyboardBuilder

logger = logging.getLogger(__name__)

dp = Dispatcher()
dp.message_created.filter(MagicData(F.fsm_context))


class Form(StatesGroup):
    name = State()
    like_bots = State()
    language = State()


@dp.message_created(CommandStart())
async def command_start(message: MessageCreated, fsm_context: FSMContext) -> None:
    await fsm_context.clear()
    await fsm_context.set_state(Form.name)
    await message.answer_text("Привет! Как тебя зовут?")


@dp.message_created(MagicFilter(F.text.casefold() == "отмена"))
async def cancel_handler(message: MessageCreated, fsm_context: FSMContext) -> None:
    current_state = await fsm_context.get_state()
    if current_state is None:
        return

    logger.info("Cancelling state %r", current_state)
    await fsm_context.clear()
    await message.answer_text("Отменено.")


@dp.message_created(StateFilter(Form.name))
async def process_name(
    message: MessageCreated,
    fsm_context: FSMContext,
) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer_text("Напиши имя текстом")
        return

    await fsm_context.update_data(name=name)
    await fsm_context.set_state(Form.like_bots)
    await message.answer_text(
        f"Приятно познакомиться, {name}!\nНравится писать ботов?",
        keyboard=KeyboardBuilder()
        .add(
            MessageButton(text="Да"),
            MessageButton(text="Нет"),
        )
        .build(),
    )


@dp.message_created(
    AndFilter(
        StateFilter(Form.like_bots),
        MagicFilter(F.text.casefold() == "нет"),
    ),
)
async def process_dont_like_write_bots(
    message: MessageCreated,
    fsm_context: FSMContext,
) -> None:
    data = await fsm_context.get_data()
    await fsm_context.clear()
    await message.answer_text("Ну ладно.\nДо встречи.")
    await show_summary(update=message, data=data, positive=False)


@dp.message_created(
    AndFilter(
        StateFilter(Form.like_bots),
        MagicFilter(F.text.casefold() == "да"),
    ),
)
async def process_like_write_bots(
    message: MessageCreated,
    fsm_context: FSMContext,
) -> None:
    await fsm_context.set_state(Form.language)
    await message.reply_text(
        "Круто! Я тоже!\nНа каком языке программировал?",
    )


@dp.message_created(StateFilter(Form.like_bots))
async def process_unknown_write_bots(message: MessageCreated) -> None:
    await message.reply_text("Не понял :(")


@dp.message_created(StateFilter(Form.language))
async def process_language(message: MessageCreated, fsm_context: FSMContext) -> None:
    language = (message.text or "").strip()
    if not language:
        await message.answer_text("Напиши название языка текстом")
        return

    data = await fsm_context.update_data(language=language)
    await fsm_context.clear()

    if language.casefold() == "python":
        await message.reply_text(
            "Python? Это тот язык, от которого у меня загораются схемы! 😉",
        )

    await show_summary(update=message, data=data)


async def show_summary(
    update: MessageCreated,
    data: MutableMapping[str, Any],
    positive: bool = True,
) -> None:
    name = data["name"]
    language = data.get("language", "<не указано>")
    text = f"Запомню: {name}, "
    text += (
        f"тебе нравится писать ботов на {language}."
        if positive
        else "тебе не нравится писать ботов, жаль..."
    )
    await update.answer_text(text=text)


def main() -> None:
    logging.basicConfig(level=logging.DEBUG)
    bot = Bot(token=os.environ["TOKEN"])
    dp.run_polling(bot)


if __name__ == "__main__":
    main()
