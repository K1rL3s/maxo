import asyncio
import logging
import os
from pathlib import Path

from magic_filter import F

from maxo import Bot, Dispatcher, Router
from maxo.fsm import FSMContext, State, StatesGroup
from maxo.fsm.key_builder import DefaultKeyBuilder
from maxo.fsm.storages.redis import RedisStorage
from maxo.integrations.magic_filter import MagicFilter
from maxo.routing.filters import Command, CommandObject, CommandStart
from maxo.types import MessageCallback, MessageCreated
from maxo.utils.builders import KeyboardBuilder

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


keyboard = (
    KeyboardBuilder()
    .add_callback(text="Перейти в состояние 1", payload="to_state_1")
    .add_callback(text="Перейти в состояние 2", payload="to_state_2")
    .add_callback(text="Очистить состояние", payload="clear_state")
    .adjust(2)
    .build()
)


@router.message_created(CommandStart())
async def start_handler(
    message: MessageCreated,
    fsm_context: FSMContext,
    current_user: DbUser,
) -> None:
    current_state = await fsm_context.get_state() or "не задано"

    await message.send_message(
        "Для связи аккаунтов отправьте своему боту в Telegram команду\n"
        f"/link {current_user.shared_id}\n"
        "Никому не передавайте этот ID.",
    )
    await message.send_message(
        text=f"Ваше текущее состояние: {current_state}",
        keyboard=keyboard,
    )


@router.message_created(Command("state"))
async def get_state_handler(message: MessageCreated, fsm_context: FSMContext) -> None:
    current_state = await fsm_context.get_state() or "не задано"
    await message.send_message(text=f"Ваше текущее состояние: {current_state}")


@router.message_created(Command("link"))
async def link_handler(
    message: MessageCreated,
    command: CommandObject,
    user_repo: UserRepo,
    current_user: DbUser,
) -> None:
    try:
        target = SharedId(int(command.args or ""))
    except ValueError:
        await message.send_message("Использование: /link <shared_id>")
        return

    if await user_repo.link_accounts(current_user, target):
        await message.send_message("Аккаунты успешно связаны!")
    else:
        await message.send_message("Общий ID не найден. Проверьте команду /link.")


@router.message_callback(MagicFilter(F.payload.in_(STATES)))
async def change_state(callback: MessageCallback, fsm_context: FSMContext) -> None:
    await callback.callback_answer()
    if callback.message is None:
        return

    target = STATES[callback.callback.unsafe_payload]
    if target is None:
        await fsm_context.clear()
    else:
        await fsm_context.set_state(target)

    current_state = await fsm_context.get_state() or "не задано"
    text = f"Ваше текущее состояние: {current_state}"
    if callback.message.body.text != text:
        await callback.edit_message(text=text, keyboard=keyboard)


async def main() -> None:
    token = os.environ["MAX_TOKEN"]
    redis_url = os.environ["REDIS_URL"]

    user_repo = UserRepo(Path(__file__).parent.parent / "db.sqlite")
    await user_repo.create_table()

    key_builder = DefaultKeyBuilder(prefix="fsm", separator=":", with_bot_id=False)
    storage = RedisStorage.from_url(url=redis_url, key_builder=key_builder)
    event_isolation = storage.create_isolation()
    try:
        dp = Dispatcher(
            disable_fsm=True,
            workflow_data={"user_repo": user_repo},
        )
        dp.update.middleware.outer(CurrentUserMiddleware())
        dp.update.middleware.outer(
            SharedFSMContextMiddleware(storage, event_isolation),
        )
        dp.include(router)

        bot = Bot(token=token)
        await dp.start_polling(bot)
    finally:
        await event_isolation.close()
        await storage.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
