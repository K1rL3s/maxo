Bot
===

Создание
--------

Для разового вызова API откройте бота через ``async with``. При входе бот
загрузит свой профиль, а при выходе закроет собственный HTTP-клиент.

.. code-block:: python

    import asyncio
    import os

    from maxo import Bot

    async def main() -> None:
        async with Bot(os.environ["TOKEN"]) as bot:
            print((await bot.me()).username)

    if __name__ == "__main__":
        asyncio.run(main())

Без контекстного менеджера бот создаёт клиент при первом обращении к
``bot.client`` или при запросе. Вызовите ``await bot.close()``, когда закончите.
Следующий запрос откроет новую сессию. Её тоже нужно закрыть.

``async with bot.context()`` закрывает собственный клиент даже при ошибке
загрузки профиля. Параметр ``auto_close=False`` оставляет клиент открытым.

Информация о боте
-----------------

- ``await bot.me()`` запрашивает ``GET /me`` один раз и сохраняет результат.
- ``await bot.get_my_info()`` запрашивает профиль заново и обновляет кеш.

При запуске Long Polling профиль загружается до обработки сообщений.
В хендлерах можно вызывать ``await bot.me()`` без нового запроса.

HTTP-клиент
-----------

Для настройки таймаутов и пула соединений передайте боту клиент
``unihttp`` через ``client=``. Создавайте его в работающем цикле событий.
Клиент, который вы передали сами, нужно закрыть самостоятельно.
Здесь это делает ``async with``.

.. code-block:: python

    import asyncio
    import os

    from aiohttp import ClientTimeout

    from maxo import Bot, Dispatcher
    from maxo.bot import default_client
    from maxo.types import MessageCreated

    async def main() -> None:
        dp = Dispatcher()

        @dp.message_created()
        async def echo(update: MessageCreated) -> None:
            await update.answer_text(update.text or "Текста нет")

        async with default_client(timeout=ClientTimeout(total=60)) as client:
            bot = Bot(os.environ["TOKEN"], client=client)
            await dp.start_polling(bot, timeout=30)

    if __name__ == "__main__":
        asyncio.run(main())

Оставляйте запас между общим таймаутом HTTP-запроса и временем ожидания
событий на стороне MAX. В примере сервер может ждать 30 секунд, а весь
запрос вместе с подключением и чтением ответа - 60 секунд.

Если нужна своя сессия ``aiohttp``, например для прокси, передайте её в
``default_client(session=...)``. Такой вариант запуска подойдёт для уже
настроенного диспетчера.

.. code-block:: python

    from aiohttp import ClientSession, ClientTimeout, TCPConnector

    from maxo import Bot, Dispatcher
    from maxo.bot import build_ssl_context, default_client

    async def run(dp: Dispatcher, token: str, proxy: str) -> None:
        async with ClientSession(
            connector=TCPConnector(ssl=build_ssl_context()),
            proxy=proxy,
            timeout=ClientTimeout(total=60),
            raise_for_status=False,
        ) as session:
            bot = Bot(token, client=default_client(session=session))
            await dp.start_polling(bot)

Оставьте ``raise_for_status=False``, чтобы maxo мог разобрать тело ответа и
выбрать :doc:`исключение по HTTP-статусу <../event-handling/errors>`.
Если передана ``session``, настройте SSL, таймауты и лимит соединений в ней.
У ``default_client`` параметры ``ssl_context``, ``timeout`` и отличающийся от
стандартного ``limit`` в этом случае вызовут ``TypeError``.

Если создаёте клиент без ``default_client``, передайте ему
``maxo.serialization.get_retort()`` в ``request_dumper`` и ``response_loader``,
а ``maxo.bot.client.BASE_URL`` в ``base_url``.

Файлы
-----

``AuthMiddleware`` добавляет токен к запросам с относительным URL на
``base_url`` клиента API. К полным URL загрузки и скачивания этот middleware
токен не добавляет.

- Обычная загрузка через ``bot.upload_media`` использует ``bot.client``,
  включая его прокси, таймауты и middleware.
- ``bot.download`` и ``bot.upload_media_resumable`` открывают отдельные сессии
  ``aiohttp``. Настройки клиента к ним не применяются.

См. :doc:`примеры отправки и скачивания файлов <../utils/upload_media>`.

.. _bot-client-migration:

Переход на сменный HTTP-клиент
------------------------------

Если вы обновляете бота после
`изменения клиента и сериализации <https://github.com/K1rL3s/maxo/pull/313>`_,
проверьте код запуска и ручную загрузку моделей.

- Замените ``await bot.start()`` на ``await bot.me()``. Старый вызов устарел.
  Свойства ``bot.state`` больше нет. Для работы с клиентом используйте
  ``bot.client``, для чтения профиля - ``await bot.me()``.
- Перенесите ``json_dumps`` и ``json_loads`` из конструктора ``Bot`` в
  ``default_client(...)``. Передайте результат как ``Bot(token, client=client)``.
- Уберите параметр ``warming_up``. При сигнале ``BeforeStartup`` диспетчер сам
  готовит сериализаторы. Если вы используете только Bot API, можно заранее
  вызвать синхронную функцию ``warm_up()`` из ``maxo.bot``. Без неё загрузчики
  и сериализаторы создаются при первом обращении.
- Вместо ``bot.retort`` используйте общий ``get_retort()`` из
  ``maxo.serialization``. Ручная загрузка модели больше не привязывает бота.
  Для одного сообщения вызовите ``message.as_(bot)``, для списка -
  ``bind_bot(messages, bot)`` из ``maxo.types``. При вызове метода через бота
  или передаче события диспетчеру :doc:`привязка <../event-handling/bot-mixin>`
  происходит автоматически.
- Импортируйте ``ErrorEvent`` и ``MaxoUpdate`` из ``maxo.routing.events``,
  а ``UpdateContext`` из ``maxo.routing.middlewares.update_context``.

Ошибки запросов
---------------

Для ответа API с ошибкой перехватывайте ``MaxBotApiError`` или нужный подкласс
из ``maxo.errors``. Сбои сети и ошибки разбора ответа обрабатываются отдельно.

При HTTP 2xx с ``"success": false`` или непустым ``error_code`` в JSON
maxo выбрасывает ``MaxBotBadRequestError``, как и при HTTP 400. Проверяйте
``status_code``, чтобы различить эти случаи. При HTTP 200 в нём останется 200.
Устаревший метод ``AddMembers`` пропускает эту проверку тела ответа и возвращает
частичный результат.

См. :ref:`api-errors` и :doc:`../event-handling/errors`.

API
---

.. autoclass:: maxo.Bot
   :members:
   :undoc-members:
   :show-inheritance:
