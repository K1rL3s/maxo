import logging
import os

from maxo import Bot, Ctx, Dispatcher
from maxo.routing.filters import BaseFilter
from maxo.types import MessageCreated, User

dp = Dispatcher()


class HelloFilter(BaseFilter[MessageCreated]):
    async def __call__(
        self,
        update: MessageCreated,
        ctx: Ctx,
    ) -> bool:
        user = ctx.get("event_from_user")
        if not isinstance(user, User) or (update.text or "").casefold() != "привет":
            return False

        ctx["name"] = user.fullname
        return True


@dp.message_created(HelloFilter())
async def my_handler(message: MessageCreated, name: str) -> None:
    await message.answer_text(f"Привет, {name}!")


def main() -> None:
    logging.basicConfig(level=logging.DEBUG)
    bot = Bot(os.environ["TOKEN"])
    dp.run_polling(bot)


if __name__ == "__main__":
    main()
