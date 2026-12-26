import asyncio
import logging
import os

from dishka import (
    AsyncContainer,
    BaseScope,
    FromDishka,
    Provider,
    Scope,
    make_async_container,
    provide,
)

from maxo import Bot, Dispatcher
from maxo.integrations.dishka import CONTAINER_NAME, setup_dishka
from maxo.routing.filters import CommandStart
from maxo.types import MessageCreated


class GreeterService:
    def greet(self, name: str) -> str:
        return f"Привет, {name}!"


class AppProvider(Provider):
    scope: BaseScope | None = Scope.APP

    @provide
    def bot(self) -> Bot:
        return Bot(os.environ["TOKEN"])

    @provide
    def dispatcher(self) -> Dispatcher:
        return Dispatcher()

    @provide
    def greeter(self) -> GreeterService:
        return GreeterService()


async def start_handler(
    message: MessageCreated,
    greeter: FromDishka[GreeterService],
) -> None:
    text = greeter.greet("друг")
    await message.answer_text(text)


async def main() -> None:
    logging.basicConfig(level=logging.DEBUG)
    container: AsyncContainer = make_async_container(AppProvider())
    try:
        bot = await container.get(Bot)
        dp = await container.get(Dispatcher)
        dp.workflow_data[CONTAINER_NAME] = container
        setup_dishka(container, dp, auto_inject=True)
        dp.message_created.handler(start_handler, CommandStart())
        await dp.start_polling(bot)
    finally:
        await container.close()


if __name__ == "__main__":
    asyncio.run(main())
