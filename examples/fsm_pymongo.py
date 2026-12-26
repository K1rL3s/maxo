import asyncio
import os

from maxo import Bot, Dispatcher, Router
from maxo.fsm import FSMContext, State, StateFilter, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.fsm.storages.pymongo import PyMongoStorage
from maxo.routing.filters import Command
from maxo.types import MessageCreated

router = Router()


class Profile(StatesGroup):
    city = State()


@router.message_created(Command("city"))
async def ask_city(update: MessageCreated, state: FSMContext | None = None) -> None:
    if state is None:
        return
    city = await state.get_value("city", "не указан")
    await state.set_state(Profile.city)
    await update.answer_text(f"Ваш город: {city}. Введите новое название.")


@router.message_created(StateFilter(Profile.city))
async def save_city(update: MessageCreated, state: FSMContext) -> None:
    city = (update.text or "").strip()
    if not city:
        await update.answer_text("Напишите название города.")
        return
    await state.update_data(city=city)
    await state.set_state(None)
    await update.answer_text("Город сохранён.")


async def main() -> None:
    keys = DefaultKeyBuilder(with_bot_id=True, with_destiny=True)
    storage = PyMongoStorage.from_url(os.environ["MONGODB_URI"], key_builder=keys)
    try:
        dp = Dispatcher(storage=storage, key_builder=keys)
        dp.include(router)
        await dp.start_polling(Bot(os.environ["TOKEN"]))
    finally:
        await storage.close()


if __name__ == "__main__":
    asyncio.run(main())
