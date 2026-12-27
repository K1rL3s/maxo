Внедрение зависимостей
======================

Данные из контекста
-------------------

Передайте общие настройки и сервисы в ``Dispatcher(workflow_data=...)``.
Первым аргументом хендлер получит событие. Значения остальных аргументов
maxo ищет в ``Ctx`` по именам параметров.

.. code-block:: python

    from maxo import Dispatcher
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    dp = Dispatcher(workflow_data={"support": "@maxo_py"})

    @dp.message_created(Command("help"))
    async def help_handler(update: MessageCreated, support: str) -> None:
        await update.answer_text(f"Напишите в {support}")

Можно передать ``support="@maxo_py"`` и в ``dp.start_polling`` или
``dp.run_polling``. Диспетчер создаёт для каждого события новый контекст
из ``workflow_data``. Сами объекты, например пул соединений, остаются общими.
Для данных одного события используйте :doc:`filters` или :doc:`middlewares`.

Dishka
------

Если сервисы зависят друг от друга или нужны на время обработки одного
события, используйте Dishka. Выполните ``pip install "maxo[dishka]"``,
объявите зависимости в провайдере и подключите контейнер до запуска диспетчера.

.. code-block:: python

    import asyncio
    import os

    from dishka import FromDishka, Provider, Scope, make_async_container, provide

    from maxo import Bot, Dispatcher
    from maxo.integrations.dishka import CONTAINER_NAME, setup_dishka
    from maxo.routing.filters import CommandStart
    from maxo.types import MessageCreated

    class Greeter:
        def greet(self) -> str:
            return "Добро пожаловать!"

    class Services(Provider):
        greeter = provide(Greeter, scope=Scope.REQUEST)

    async def main() -> None:
        container = make_async_container(Services())
        try:
            dp = Dispatcher(workflow_data={CONTAINER_NAME: container})
            setup_dishka(container, dp, auto_inject=True)

            @dp.message_created(CommandStart())
            async def start(
                update: MessageCreated, greeter: FromDishka[Greeter]
            ) -> None:
                await update.answer_text(greeter.greet())

            await dp.start_polling(Bot(os.environ["TOKEN"]))
        finally:
            await container.close()

    if __name__ == "__main__":
        asyncio.run(main())

При ``auto_inject=True`` интеграция обходит зарегистрированные обработчики
во время ``BeforeStartup``. Dishka выбирает зависимость по типу внутри
``FromDishka``. Для ``Scope.REQUEST`` экземпляр живёт в пределах одного
апдейта, для ``Scope.APP`` - до закрытия основного контейнера.

Если хотите отмечать обработчики вручную, укажите ``auto_inject=False``.
Вместо регистрации выше используйте ``@inject`` под декоратором хендлера.

.. code-block:: python

    from maxo.integrations.dishka import inject

    @dp.message_created(CommandStart())
    @inject
    async def start(update: MessageCreated, greeter: FromDishka[Greeter]) -> None:
        await update.answer_text(greeter.greet())

Границы автоматической подстановки
----------------------------------

В фильтрах и мидлварях, которые выполняются после ``DishkaMiddleware``,
запрашивайте зависимость у контейнера из ``ctx`` явно.

.. code-block:: python

    from maxo import Ctx
    from maxo.integrations.dishka import CONTAINER_NAME

    async def greeting(ctx: Ctx) -> str:
        service = await ctx[CONTAINER_NAME].get(Greeter)
        return service.greet()

Для :doc:`сигналов <signals>` диспетчер создаёт отдельные контексты.
``DishkaMiddleware`` обрабатывает только обновления. При ``auto_inject=True``
сам ``setup_dishka`` добавляет контейнер только во время своего обработчика
``BeforeStartup``. Ранее зарегистрированные обработчики могут выполниться
до него. Без контейнера в контексте автоматическая подстановка может
завершиться с ``KeyError`` даже при остановке бота.

Поэтому пример передаёт основной контейнер в ``workflow_data`` под ключом
``CONTAINER_NAME``. В сигналах доступны зависимости уровня ``Scope.APP``.
На время обработки апдейта мидлварь заменяет контейнер в его контексте
на дочерний, где можно получать зависимости уровня ``Scope.REQUEST``.
