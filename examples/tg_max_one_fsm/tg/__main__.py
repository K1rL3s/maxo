import asyncio
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.base import DefaultKeyBuilder
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from ..ids import SharedId
from ..user_repo import DbUser, UserRepo
from .current_user import CurrentUserMiddleware
from .fsm_context import SharedFSMContextMiddleware

router = Router()


class MyStates(StatesGroup):
    state1 = State()
    state2 = State()


STATES = {
    "to_state_1": MyStates.state1,
    "to_state_2": MyStates.state2,
    "clear_state": None,
}


def get_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Перейти в состояние 1", callback_data="to_state_1")
    builder.button(text="Перейти в состояние 2", callback_data="to_state_2")
    builder.button(text="Очистить состояние", callback_data="clear_state")
    builder.adjust(2)
    return builder.as_markup()


@router.message(CommandStart())
async def start_handler(
    message: Message,
    current_user: DbUser,
    state: FSMContext,
) -> None:
    current_state = await state.get_state() or "не задано"

    await message.answer(
        "Для связи аккаунтов отправьте своему боту в MAX команду\n"
        f"/link {current_user.shared_id}\n"
        "Никому не передавайте этот ID.",
    )
    await message.answer(
        f"Ваше текущее состояние: {current_state}",
        reply_markup=get_keyboard(),
    )


@router.message(Command("state"))
async def get_state_handler(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state() or "не задано"
    await message.answer(f"Ваше текущее состояние: {current_state}")


@router.message(Command("link"))
async def link_handler(
    message: Message,
    command: CommandObject,
    user_repo: UserRepo,
    current_user: DbUser,
) -> None:
    try:
        target = SharedId(int(command.args or ""))
    except ValueError:
        await message.answer("Использование: /link <shared_id>")
        return

    if await user_repo.link_accounts(current_user, target):
        await message.answer("Аккаунты успешно связаны!")
    else:
        await message.answer("Общий ID не найден. Проверьте команду /link.")


@router.callback_query(F.data.in_(STATES))
async def change_state(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if not isinstance(callback.message, Message) or callback.data is None:
        return

    target = STATES[callback.data]
    if target is None:
        await state.clear()
    else:
        await state.set_state(target)

    current_state = await state.get_state() or "не задано"
    text = f"Ваше текущее состояние: {current_state}"
    if callback.message.text != text:
        await callback.message.edit_text(text, reply_markup=get_keyboard())


async def main() -> None:
    token = os.environ["TG_TOKEN"]
    redis_url = os.environ["REDIS_URL"]

    user_repo = UserRepo(Path(__file__).parent.parent / "db.sqlite")
    await user_repo.create_table()

    key_builder = DefaultKeyBuilder(prefix="fsm", separator=":", with_bot_id=False)
    storage = RedisStorage.from_url(url=redis_url, key_builder=key_builder)
    event_isolation = storage.create_isolation()
    try:
        dp = Dispatcher(
            disable_fsm=True,
            user_repo=user_repo,
        )
        dp.update.outer_middleware(CurrentUserMiddleware())
        dp.update.outer_middleware(
            SharedFSMContextMiddleware(storage, event_isolation),
        )
        dp.include_router(router)

        bot = Bot(token=token)

        await dp.start_polling(bot)
    finally:
        await event_isolation.close()
        await storage.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
