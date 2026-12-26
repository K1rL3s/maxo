import logging
import os

from magic_filter import F

from maxo import Bot, Dispatcher, Router, html
from maxo.enums import TextFormat
from maxo.fsm import FSMContext, State, StateFilter, StatesGroup
from maxo.integrations.magic_filter import MagicData
from maxo.routing.filters import CommandStart
from maxo.types import MessageCreated

router = Router(__name__)
router.message_created.filter(MagicData(F.fsm_context))


class UserRegistrationStatesGroup(StatesGroup):
    INPUT_NAME = State()
    INPUT_AGE = State()


@router.message_created(CommandStart())
async def start_handler(update: MessageCreated, state: FSMContext) -> None:
    await state.clear()
    await update.reply_text("Привет. Заполни анкету. Введи имя.")
    await state.set_state(UserRegistrationStatesGroup.INPUT_NAME)


@router.message_created(StateFilter(UserRegistrationStatesGroup.INPUT_NAME))
async def input_name_handler(update: MessageCreated, state: FSMContext) -> None:
    text = (update.text or "").strip()
    if not text:
        await update.answer_text("Отправь текстовое сообщение")
        return

    await update.answer_text(
        f"Анкета\n<b>Имя</b>: {html.quote(text)}\nТеперь отправь возраст",
        format=TextFormat.HTML,
    )

    await state.update_data(name=text)
    await state.set_state(UserRegistrationStatesGroup.INPUT_AGE)


@router.message_created(StateFilter(UserRegistrationStatesGroup.INPUT_AGE))
async def input_age_handler(update: MessageCreated, state: FSMContext) -> None:
    text = (update.text or "").strip()
    if not text:
        await update.answer_text("Отправь текстовое сообщение")
        return

    if not text.isdecimal():
        await update.answer_text("Ты отправил не возраст. Попробуй еще раз")
        return

    name = await state.get_value("name")
    await update.answer_text(
        f"Анкета заполнена\n<b>Имя</b>: {html.quote(str(name))}\n"
        f"<b>Возраст</b>: {int(text)}",
        format=TextFormat.HTML,
    )

    await state.clear()


dp = Dispatcher()
dp.include(router)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    bot = Bot(os.environ["TOKEN"])
    dp.run_polling(bot)


if __name__ == "__main__":
    main()
