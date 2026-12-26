Мидлвари
========

Мидлварь может записать данные в контекст, вызвать следующий этап обработки
через ``await next(ctx)`` и получить его результат. Например, она может
передать настройку хендлеру или измерить время его работы.

Когда выполняется мидлварь
--------------------------

- Внешняя (``outer``) оборачивает проверку фильтров наблюдателя, поиск
  обработчика и обход дочерних роутеров. Данные из неё доступны фильтрам.
- Внутренняя (``inner``) выполняется после успешной проверки фильтров
  конкретного обработчика. В ней доступны данные фильтров и :doc:`flags`.

.. mermaid::

    graph TD
        Event["Входящее событие"] --> Outer["Внешняя мидлварь"]
        Outer --> Filters{"Прошли фильтры обработчика?"}
        Filters -- Да --> Inner["Внутренняя мидлварь"]
        Inner --> Handler["Обработчик"]
        Filters -- Нет --> Next["Поиск следующего обработчика"]

При запуске диспетчер добавляет внутренние мидлвари родительского
роутера перед внутренними мидлварями дочернего для того же типа события.
Зарегистрируйте мидлвари до :doc:`запуска <signals>`.

Данные для фильтров и обработчиков
----------------------------------

Внешняя мидлварь получает идентификатор отправителя из события и добавляет
в ``ctx`` признак администратора. У поста канала отправителя может не быть.

.. code-block:: python

    from maxo import BaseMiddleware, Ctx, Dispatcher
    from maxo.routing.filters import Command
    from maxo.routing.interfaces import NextMiddleware
    from maxo.types import MessageCreated

    class RoleMiddleware(BaseMiddleware[MessageCreated]):
        def __init__(self, admins: set[int]) -> None:
            self.admins = admins

        async def __call__(
            self,
            update: MessageCreated,
            ctx: Ctx,
            next: NextMiddleware[MessageCreated],
        ) -> object:
            user_id = update.user_id
            ctx["is_admin"] = user_id is not None and user_id in self.admins
            return await next(ctx)

    dp = Dispatcher()
    dp.message_created.middleware.outer(RoleMiddleware({42}))

    @dp.message_created(Command("role"))
    async def role(update: MessageCreated, is_admin: bool) -> None:
        await update.answer_text("Администратор" if is_admin else "Пользователь")

Именованный аргумент ``is_admin`` получает значение из контекста.
Для общих настроек и зависимостей из контейнера см. :doc:`dependency_injection`.

Измерение времени
-----------------

Мидлварью может быть и асинхронная функция. Подключите её через декоратор
со скобками. В примере запись в журнал попадёт даже при исключении в хендлере.

.. code-block:: python

    import logging
    from time import monotonic

    from maxo import Ctx, Router
    from maxo.routing.interfaces import NextMiddleware
    from maxo.types import MessageCreated

    router = Router()

    @router.message_created.middleware.inner()
    async def duration(
        update: MessageCreated,
        ctx: Ctx,
        next: NextMiddleware[MessageCreated],
    ) -> object:
        started = monotonic()
        try:
            return await next(ctx)
        finally:
            logging.info("Обработка сообщения заняла %.3f с", monotonic() - started)

Возвращайте результат ``next(ctx)`` без изменений, чтобы сохранить
:doc:`порядок поиска обработчиков <routers>`. Если не вызвать ``next(ctx)`` и
вернуть ``None``, диспетчер сочтёт событие обработанным.

Другие способы регистрации
---------------------------

Для одного и того же наблюдателя ``observer`` эквивалентны следующие вызовы.

- ``observer.middleware(mw)`` и ``observer.middleware.inner(mw)`` добавляют
  внутреннюю мидлварь.
- ``observer.outer_middleware(mw)`` и ``observer.middleware.outer(mw)`` добавляют
  внешнюю мидлварь.
- ``observer.middleware.register(mw)`` добавляет внутреннюю мидлварь и
  возвращает её. Для внешней используйте ``observer.outer_middleware.register(mw)``.

Передавайте готовый экземпляр класса или асинхронную функцию.
