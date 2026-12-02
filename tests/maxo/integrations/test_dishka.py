import inspect
from unittest.mock import AsyncMock, MagicMock

import pytest
from dishka import (
    AsyncContainer,
    FromDishka,
    Provider,
    Scope,
    make_async_container,
    provide,
)

from maxo import Bot, Dispatcher
from maxo.enums import ChatType
from maxo.integrations.dishka import CONTAINER_NAME, inject, setup_dishka
from maxo.routing.events import MaxoUpdate
from maxo.routing.signals.startup import BeforeStartup
from maxo.types import Message, MessageBody, MessageCreated, Recipient
from tests.constants import NOW


class MyService:
    def do_something(self) -> str:
        return "done"


class MyProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def get_service(self) -> MyService:
        return MyService()


@pytest.fixture
def update() -> MessageCreated:
    return MessageCreated(
        message=Message(
            body=MessageBody(mid="test", seq=1),
            recipient=Recipient(chat_type=ChatType.DIALOG, chat_id=1),
            timestamp=NOW,
        ),
        timestamp=NOW,
    )


@pytest.fixture
def bot() -> Bot:
    return MagicMock(spec=Bot)


async def test_dishka_auto_inject(update: MessageCreated, bot: Bot) -> None:
    service_mock = MagicMock(spec=MyService)
    service_mock.do_something.return_value = "mocked_done"

    class TestProvider(Provider):
        @provide(scope=Scope.REQUEST)
        def get_service(self) -> MyService:
            return service_mock

    container = make_async_container(TestProvider())

    dp = Dispatcher()

    setup_dishka(container, dp, auto_inject=True)

    handler_mock = AsyncMock()

    @dp.message_created()
    async def my_handler(
        _: MessageCreated,
        service: FromDishka[MyService],
    ) -> None:
        await handler_mock(service.do_something())

    await dp.feed_signal(BeforeStartup())
    await dp.feed_max_update(MaxoUpdate(update=update), bot)

    handler_mock.assert_awaited_once_with("mocked_done")
    await container.close()


def test_inject_additional_container_param_annotated_as_async_container() -> None:
    # Регрессия #301: inject должен указать AsyncContainer для dishka_container.
    # Без зависимости FromDishka wrap_injection не добавит параметр в сигнатуру.
    async def handler(service: FromDishka[MyService]) -> None:
        del service

    wrapped = inject(handler)
    param = inspect.signature(wrapped).parameters[CONTAINER_NAME]

    assert param.annotation is AsyncContainer


async def test_dishka_no_auto_inject(update: MessageCreated, bot: Bot) -> None:
    class TestProvider(Provider):
        @provide(scope=Scope.REQUEST)
        def get_service(self) -> MyService:
            return MyService()

    container = make_async_container(TestProvider())

    dp = Dispatcher()

    setup_dishka(container, dp, auto_inject=False)

    handler_mock = AsyncMock()

    @dp.message_created()
    async def my_handler(
        message: MessageCreated,
        service: FromDishka[MyService],
    ) -> None:
        await handler_mock(service.do_something())

    await dp.feed_signal(BeforeStartup())
    with pytest.raises(TypeError):
        await dp.feed_update(update, bot)

    handler_mock.assert_not_awaited()
    await container.close()
