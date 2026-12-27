Bot
===

Создание
--------

.. code-block:: python

    from maxo import Bot

    bot = Bot("TOKEN")

    # Загрузить информацию о боте и закрыть сессию на выходе
    async with Bot("TOKEN") as bot:
        print((await bot.me()).username)

HTTP-сессия создаётся лениво при первом запросе и закрывается в ``bot.close()``.
Запрос после ``close()`` откроет новую сессию: так одного бота можно запустить
повторно, например вторым ``run_polling``. Такую сессию тоже нужно закрыть
``bot.close()``, иначе aiohttp предупредит о незакрытой сессии.

``async with bot.context()`` загружает сведения о боте и закрывает свой HTTP-клиент
даже при ошибке загрузки. Чтобы оставить клиент открытым, используйте
``async with bot.context(auto_close=False)`` и закройте его позже через
``await bot.close()``.

Информация о боте
-----------------

- ``await bot.me()`` - запрашивает ``GET /me`` только при первом вызове, дальше отдаёт сохранённое.
- ``await bot.get_my_info()`` - всегда идёт в API и обновляет то, что отдаёт ``me()``.

Polling, webhook и ``async with bot`` загружают информацию сами, поэтому в хендлерах ``await bot.me()`` запроса не делает.

HTTP-клиент
-----------

Запросы к API идут через сменный HTTP-клиент unihttp ``bot.client``, по умолчанию ``default_client()``.

Токен ставит ``AuthMiddleware``, и только на относительный URL - то есть на ``base_url`` клиента API. На полный URL (вложение, ссылка на загрузку) он не уходит.

Сменить сессию, например на aiohttp с прокси:

.. code-block:: python

    from aiohttp import ClientSession, ClientTimeout, TCPConnector

    from maxo.bot.client import build_ssl_context, default_client

    session = ClientSession(
        connector=TCPConnector(ssl=build_ssl_context()),
        proxy="http://proxy:3128",
        timeout=ClientTimeout(total=60),
        raise_for_status=False,
    )
    bot = Bot("TOKEN", client=default_client(session=session))

При передаче своей сессии используйте ``raise_for_status=False``, чтобы maxo
мог разобрать ответ API. Например, HTTP 429 преобразуется в
``MaxBotTooManyRequestsError``.

Сериализация, разбор ответов и базовый URL берутся из клиента. Если собираете клиент сами, передайте ``get_retort()`` в ``request_dumper`` и ``response_loader`` и ``base_url=maxo.bot.client.BASE_URL``.

Переданный снаружи клиент бот не закрывает.

Файлы
-----

Токен бота уходит только в запросы к API MAX: ``Authorization`` ставится лишь
на относительные URL методов, поэтому на хосты загрузки и скачивания он не
попадает.

- Обычная загрузка по ``upload_url`` (``bot.upload_media``) идёт через
  ``bot.client``: к ней применяются его настройки (proxy, таймауты) и middleware.
- ``Bot.download`` и resumable-загрузка (``bot.upload_media_resumable``) идут
  через отдельную ``aiohttp``-сессию, а не ``bot.client``. Настройки и middleware
  клиента к ним не применяются.

Прогрев
-------

Конструктор ``Bot`` ничего не прогревает. Загрузчики и дамперы общего ``get_retort()`` собираются лениво на первом запросе (около 2 с для всех методов). ``Dispatcher`` вызывает ``maxo.bot.warming_up.warm_up()`` при сигнале ``BeforeStartup``, поэтому polling и webhook прогреваются сами. Если ``Bot`` используется как API-клиент, вызовите ``warm_up()`` вручную.

Ошибки запросов
---------------

Все исключения - в ``maxo.errors``, общий предок - ``MaxoError``.

- ``MaxBotApiError`` - API вернул ошибку. При HTTP-ошибке maxo выбирает
  подкласс по статусу ответа, например ``MaxBotNotFoundError`` или
  ``MaxBotServerError``. Поле ``status_code`` хранит HTTP-статус ответа,
  ``raw_data`` - исходное тело, а ``code``, ``error`` и ``message`` - данные ошибки.

  При HTTP 2xx с ``"success": false`` или непустым ``error_code`` в JSON
  maxo выбрасывает ``MaxBotBadRequestError``, как и при HTTP 400. Проверяйте
  ``status_code``, чтобы различить эти случаи. При HTTP 200 в нём останется 200.
  Устаревший метод ``AddMembers`` пропускает эту проверку тела ответа и возвращает
  частичный результат.
- ``adaptix.load_error.LoadError`` - ответ не разобрался в модель maxo. Пробрасывается как есть, вместе с путём до поля.
- ``MaxBotNetworkError`` (и ``MaxBotTimeoutError``) - запрос не дошёл, повтор может помочь. ``MaxBotRequestError`` - запрос не собрать или не отправить (кривой URL и т.п.), повтор не поможет.

.. code-block:: python

    from maxo.errors import MaxBotForbiddenError, MaxBotNetworkError

    try:
        await bot.send_message(chat_id=chat_id, text="Привет")
    except MaxBotForbiddenError:
        ...  # бота удалили из чата
    except MaxBotNetworkError:
        ...  # повторить позже

.. _bot-rate-limits:

Повтор запросов после HTTP 429
------------------------------

Если Bot API отвечает HTTP 429, по умолчанию вы сразу получаете исключение
``maxo.errors.MaxBotTooManyRequestsError``. В поле ``retry_after`` доступна
исходная строка заголовка ``Retry-After`` или ``None``, если заголовка нет.
При загрузке по частям бот тоже сохраняет заголовок, но запрос не повторяет.
Чтобы бот повторял запросы к API после такой ошибки, подключите мидлварь.

.. code-block:: python

    from maxo import Bot
    from maxo.bot.middlewares import RateLimitRetryMiddleware

    async def notify(token: str, chat_id: int) -> None:
        async with Bot(token, middleware=[RateLimitRetryMiddleware()]) as bot:
            await bot.send_message(chat_id=chat_id, text="Отчёт готов")

По умолчанию мидлварь делает до трёх повторов на один вызов API
(``max_retries=3``). Первая попытка в это число не входит. При ``max_retries=0``
повторов нет. Если попытки закончились, вы получите последнее исключение.

- Мидлварь принимает ``Retry-After`` в виде целого числа секунд от нуля или
  будущей даты в формате HTTP. Если ждать нужно дольше ``backoff_config.max_delay``
  (по умолчанию 60 секунд), мидлварь сразу передаёт ошибку вызывающему коду.
- Если заголовок отсутствует, некорректен или дата уже прошла, мидлварь
  рассчитывает паузу по ``maxo.backoff.BackoffConfig``. По умолчанию
  ``min_delay=1``, ``max_delay=60``, ``factor=2``, ``jitter=0.1``. Свои настройки
  передайте в ``RateLimitRetryMiddleware(backoff_config=...)``.
- Повторы работают для запросов с относительным URL без тела или с объектом
  либо массивом JSON. Мидлварь не повторяет отправку файлов, форм и потоков,
  запросы по полному URL или на адрес вида ``//host/path``. При таймауте или
  другом HTTP-статусе она сразу передаёт ошибку вызывающему коду.

У :doc:`поллинга <../event-handling/long-polling>` свои паузы после ошибок
``get_updates``. Мидлварь не добавляет паузу между успешными запросами.

Отправка серии сообщений в один чат
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Для ``platform-api2.max.ru`` MAX указывает `лимит в 30 запросов в секунду`_.
В один диалог, групповой чат или канал можно отправить
`до двух сообщений в секунду`_. Чтобы выдержать интервал внутри одной серии,
сделайте паузу между отправками.

.. _лимит в 30 запросов в секунду: https://dev.max.ru/docs/chatbots/bots-coding/prepare
.. _до двух сообщений в секунду: https://dev.max.ru/docs-api/methods/POST/messages

.. code-block:: python

    import asyncio
    from collections.abc import Iterable

    from maxo import Bot

    async def send_batch(bot: Bot, chat_id: int, texts: Iterable[str]) -> None:
        for index, text in enumerate(texts):
            if index:
                await asyncio.sleep(0.5)
            await bot.send_message(chat_id=chat_id, text=text)

Параллельные вызовы ``send_batch`` не координируют отправку. Если в один чат
пишут несколько обработчиков или процессов, используйте общую очередь для
этого чата. Отдельно учитывайте все запросы к API, включая повторы.
По одному ``message_id`` или ``callback_id`` мидлварь не может определить
``chat_id``. Ставьте такие операции в очередь там, где известен адресат.

API
---

.. autoclass:: maxo.Bot
   :members:
   :undoc-members:
   :show-inheritance:
