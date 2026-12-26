Сигналы
=======

Сигналы - это события жизненного цикла бота, которые позволяют выполнять код
на определённых этапах запуска и остановки. В отличие от обновлений (updates),
сигналы генерируются самим фреймворком, а не приходят от API MAX.ru.


Доступные сигналы
-----------------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Сигнал
     - Когда вызывается
   * - ``BeforeStartup``
     - Перед запросом профиля бота в поллинге. Диспетчер готовит
       сериализаторы, проверяет дерево роутеров и настраивает мидлвари.
   * - ``AfterStartup``
     - **После** подключения бота к API, но **до** получения первого обновления. Бот уже авторизован, можно отправлять сообщения.
   * - ``BeforeShutdown``
     - Получение обновлений остановлено. Бот ещё активен, можно отправлять прощальные сообщения.
   * - ``AfterShutdown``
     - Последний сигнал. При ``auto_close_bot=True`` поллер затем вызовет
       ``bot.close()``. Если вы передали боту свой :doc:`клиент <../botapi/bot>`,
       закройте его самостоятельно.


Порядок вызова
--------------

Ниже показаны штатные запуск и остановка поллинга. При отмене задачи
сигналы остановки могут не прийти. См. :doc:`long-polling`.

.. code-block:: text

    BeforeStartup          ← проверка роутеров и настройка мидлварей
        ↓
    бот запрашивает bot.me()
        ↓
    AfterStartup           ← бот готов к работе
        ↓
    ... обработка обновлений ...
        ↓
    BeforeShutdown         ← бот ещё активен
        ↓
    AfterShutdown          ← бот ещё активен
        ↓
    бот отключается от API


Регистрация обработчиков
------------------------

Обработчики сигналов регистрируются через одноимённые атрибуты роутера или диспетчера.
Можно использовать как декоратор, так и метод ``handler()``.

Через декоратор
~~~~~~~~~~~~~~~

.. code-block:: python

    import os

    from maxo import Bot, Dispatcher

    dispatcher = Dispatcher()

    @dispatcher.after_startup()
    async def on_startup(bot: Bot) -> None:
        info = await bot.me()
        print(f"Бот @{info.username} запущен!")

    @dispatcher.before_shutdown()
    async def on_shutdown(bot: Bot) -> None:
        print("Бот останавливается...")

    if __name__ == "__main__":
        dispatcher.run_polling(Bot(os.environ["TOKEN"]))


Через метод ``handler()``
~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    from maxo import Bot, Dispatcher

    async def on_startup(bot: Bot) -> None:
        print(f"Бот @{(await bot.me()).username} запущен!")

    dispatcher = Dispatcher()
    dispatcher.after_startup.handler(on_startup)


Сигналы в дочерних роутерах
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Сигналы поддерживаются не только в ``Dispatcher``, но и в обычных ``Router``.
При запуске фреймворк обходит всё дерево роутеров и вызывает обработчики
сигналов на каждом уровне:

.. code-block:: python

    import os

    from maxo import Bot, Dispatcher, Router

    router = Router()

    @router.after_startup()
    async def on_router_startup(bot: Bot) -> None:
        print("Роутер готов к работе")

    @router.before_shutdown()
    async def on_router_shutdown() -> None:
        print("Роутер завершает работу")

    dispatcher = Dispatcher()
    dispatcher.include(router)

    if __name__ == "__main__":
        dispatcher.run_polling(Bot(os.environ["TOKEN"]))


Типичные сценарии
-----------------

Инициализация ресурсов
~~~~~~~~~~~~~~~~~~~~~~

Соединения, которые нужно закрывать даже при отмене задачи или ошибке
запуска, открывайте в контекстном менеджере вокруг ``start_polling``.
Пример с Redis требует ``pip install "maxo[redis]"``.

.. code-block:: python

    from redis.asyncio import Redis

    from maxo import Bot, Dispatcher

    async def run(dp: Dispatcher, bot: Bot, redis_url: str) -> None:
        async with Redis.from_url(redis_url) as redis:
            await dp.start_polling(bot, redis=redis)

Хендлеры могут получить клиент по имени ``redis``.
Подробнее о :doc:`передаче зависимостей <dependency_injection>`.

Уведомление администратора
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: python

    from maxo import Bot, Dispatcher

    dispatcher = Dispatcher()
    ADMIN_USER_ID = 123456

    @dispatcher.after_startup()
    async def notify_admin(bot: Bot) -> None:
        await bot.send_message(user_id=ADMIN_USER_ID, text="Бот запущен!")

    @dispatcher.before_shutdown()
    async def notify_admin_shutdown(bot: Bot) -> None:
        await bot.send_message(user_id=ADMIN_USER_ID, text="Бот останавливается.")


Внедрение зависимостей (``workflow_data``)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Данные, помещённые в ``dispatcher.workflow_data`` в обработчике сигнала,
будут доступны во всех обработчиках обновлений через контекст (``Ctx``):

.. code-block:: python

    from maxo import Dispatcher
    from maxo.types import MessageCreated

    dispatcher = Dispatcher()

    @dispatcher.after_startup()
    async def setup_config() -> None:
        dispatcher.workflow_data["admin_ids"] = [123, 456, 789]

    @dispatcher.message_created()
    async def handler(update: MessageCreated, admin_ids: list[int]) -> None:
        if update.user_id is not None and update.user_id in admin_ids:
            await update.answer_text("Привет, админ!")

Пропуск обработчика и исключения
--------------------------------

``raise SkipHandler`` из ``maxo.routing.sentinels`` в обработчике сигнала
завершает только этот обработчик: остальные обработчики сигнала на этом и
дочерних роутерах всё равно вызываются.

Любое другое исключение из обработчика сигнала не попадает в обработчики
``@router.error()``: :class:`~maxo.routing.events.ErrorEvent` описывает
ошибку при обработке обновления, а сигнал обновлением не является. Исключение
прерывает обход обработчиков и доходит до вызывающего кода: ``run_polling`` и
``start_polling`` завершаются с ним, а в вебхуках его получает веб-фреймворк
из ``on_startup`` или ``on_shutdown``. Если бот должен запуститься даже при
ошибке отправки сообщения, перехватите её внутри самого обработчика.

.. code-block:: python

    import logging

    from maxo import Bot, Dispatcher
    from maxo.errors import MaxoError

    dispatcher = Dispatcher()
    ADMIN_USER_ID = 123456

    @dispatcher.after_startup()
    async def notify_admin(bot: Bot) -> None:
        try:
            await bot.send_message(user_id=ADMIN_USER_ID, text="Бот запущен!")
        except MaxoError:
            logging.exception("Не удалось уведомить администратора")

Отличие от обработчиков обновлений
-----------------------------------

.. list-table::
   :header-rows: 1
   :widths: 35 35 30

   * - Свойство
     - Обработчик обновления
     - Обработчик сигнала
   * - Источник события
     - API MAX.ru
     - Фреймворк
   * - Вызывается
     - При каждом обновлении
     - Один раз (при старте / остановке)
   * - Первый совпавший
     - Да, только первый обработчик
     - Нет, **все** зарегистрированные обработчики
   * - Доступ к ``bot``
     - Всегда
     - Во всех сигналах; если бота закрывает транспорт, сессия закрывается после ``AfterShutdown``
   * - Ошибки
     - Уходят в ``@router.error()``
     - Не уходят в ``@router.error()``, доходят до вызывающего кода
