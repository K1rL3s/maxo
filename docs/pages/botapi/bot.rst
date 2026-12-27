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

Исключения maxo и коды ошибок импортируйте из ``maxo.errors``.
Для совместимости те же классы доступны в ``maxo.exceptions``.

- ``MaxBotApiError`` означает, что API вернул ошибку. У исключения есть
  поля ``code``, ``error``, ``message`` и исходные данные ``raw_data``. Поле
  ``status_code`` хранит HTTP-статус ответа.
- ``MaxBotNetworkError`` сообщает о сбое сети, его подкласс ``MaxBotTimeoutError`` -
  об истечении таймаута. К этому моменту сервер уже мог принять запрос.
- При ``MaxBotRequestError`` сначала исправьте причину ошибки, например неверный URL.

Общий предок этих исключений - ``MaxoError``. Если ответ не удалось загрузить
в модель, ``adaptix`` может выбросить ``adaptix.load_error.LoadError`` с путём
до поля. Обрабатывайте его отдельно.

Коды ошибок MAX
~~~~~~~~~~~~~~~

Ошибки HTTP 4xx можно перехватить через ``MaxBotClientError``, а 5xx -
через ``MaxBotServerError``. По статусу maxo выбирает более узкий класс,
если он есть, а по коду из тела ответа уточняет причину.

Например, при HTTP 404 с кодом ``chat.not.found`` возникнет
``MaxBotChatNotFoundError``. Прежний обработчик ``except MaxBotNotFoundError``
тоже поймает эту ошибку, поэтому ставьте обработчик подкласса первым.

.. code-block:: python

    import logging

    from maxo import Bot
    from maxo.errors import MaxBotChatNotFoundError, MaxBotNotFoundError
    from maxo.types import Chat

    async def find_chat(bot: Bot, chat_id: int) -> Chat | None:
        try:
            return await bot.get_chat(chat_id=chat_id)
        except MaxBotChatNotFoundError:
            return None
        except MaxBotNotFoundError as exc:
            logging.warning("Чат %s, код ошибки MAX %s", chat_id, exc.code)
            raise

``ExceptionTypeFilter`` по умолчанию учитывает подклассы. При
``use_subclass=False`` фильтр на ``MaxBotNotFoundError`` не сработает
для ``MaxBotChatNotFoundError``.

====  ========================  ===================================
HTTP  Код MAX                   Подкласс
====  ========================  ===================================
400   ``attachment.not.ready``  ``MaxBotAttachmentNotReadyError``
400   ``proto.payload``         ``MaxBotInvalidPayloadError``
401   ``verify.token``          ``MaxBotInvalidTokenError``
403   ``verify.token``          ``MaxBotForbiddenTokenError``
403   ``access.denied``         ``MaxBotAccessDeniedError``
403   ``chat.denied``           ``MaxBotChatDeniedError``
404   ``chat.not.found``        ``MaxBotChatNotFoundError``
404   ``not.found``             ``MaxBotResourceNotFoundError``
500   ``internal.error``        ``MaxBotInternalError``
====  ========================  ===================================

Код ``verify.token`` при HTTP 401 даёт подкласс ``MaxBotUnauthorizedError``,
а при HTTP 403 - подкласс ``MaxBotForbiddenError``. Если код неизвестен или
не подходит к статусу, сохраняется класс по статусу. Например, при HTTP 429
даже с кодом ``chat.not.found`` возникнет ``MaxBotTooManyRequestsError``.

В ``exc.code`` maxo сохраняет код из ``code`` или ``error_code`` как строку,
даже если код неизвестен. Строку можно сравнивать с элементами перечисления
``MaxBotErrorCode``, например ``exc.code == MaxBotErrorCode.CHAT_NOT_FOUND``.

При HTTP 2xx с ``"success": false`` или непустым ``error_code`` в JSON
maxo выбрасывает ``MaxBotBadRequestError`` или его подкласс, как при HTTP 400.
При HTTP 200 в ``exc.status_code`` останется 200.
В обоих случаях, если кода нет или он равен ``proto.payload``, maxo проверяет
ещё и поле ``error`` или ``error_data``. Значение ``attachment.not.ready``
даёт ``MaxBotAttachmentNotReadyError``. Например, при HTTP 200 с
``error_code="proto.payload"`` и ``error_data="attachment.not.ready"`` в
``exc.code`` останется ``proto.payload``, а в ``exc.error`` - ``attachment.not.ready``.

Частичный результат AddMembers
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Устаревший метод ``AddMembers`` при HTTP 2xx с ``"success": false`` возвращает
``ModifyMembersResult``. Если в ответе есть список ``failed_user_details``,
у каждого элемента ``user_ids`` содержит ID участников, а ``error_code`` -
причину отказа. При загрузке ``FailedUserDetails.error_code`` maxo преобразует
``add.participant.privacy`` в ``AddMembersErrorCode.PRIVACY``,
``add.participant.not.found`` в ``AddMembersErrorCode.NOT_FOUND``.
Неизвестный код останется строкой.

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
