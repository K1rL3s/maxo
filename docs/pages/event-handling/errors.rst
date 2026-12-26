Обработка ошибок
================

Исключение можно поймать в месте вызова API или обработать через
``@router.error()``. Первый вариант удобен, когда в том же хендлере нужно
продолжить работу. Второй позволяет задать общую реакцию для нескольких
обработчиков.

.. _api-errors:

Ошибки Bot API
--------------

Исключения maxo доступны в ``maxo.errors``. Их общий предок - ``MaxoError``.
При ошибке API maxo выбирает подкласс ``MaxBotApiError`` по HTTP-статусу.

.. list-table::
   :header-rows: 1

   * - HTTP
     - Исключение
   * - 400
     - ``MaxBotBadRequestError``
   * - 401
     - ``MaxBotUnauthorizedError``
   * - 403
     - ``MaxBotForbiddenError``
   * - 404
     - ``MaxBotNotFoundError``
   * - 405
     - ``MaxBotMethodNotAllowedError``
   * - 415
     - ``MaxBotUnsupportedMediaTypeError``
   * - 429
     - ``MaxBotTooManyRequestsError``
   * - Прочие 4xx
     - ``MaxBotClientError``
   * - 500
     - ``MaxBotUnknownServerError``
   * - 502
     - ``MaxBotBadGatewayError``
   * - 503
     - ``MaxBotServiceUnavailableError``
   * - Прочие 5xx
     - ``MaxBotServerError``

``MaxBotClientError`` объединяет все исключения для 4xx,
``MaxBotServerError`` - для 5xx. У ошибки есть поля ``status_code``,
``code``, ``error``, ``message`` и исходные данные ``raw_data``.

Если HTTP-запрос успешен, но JSON содержит ``"success": false`` или
непустой ``error_code``, maxo вызывает ``MaxBotBadRequestError``.
В этом случае ``status_code`` равен 400 даже при ответе HTTP 200.
Устаревший метод ``AddMembers`` допускает частичный успех и возвращает
результат без этой проверки.

.. code-block:: python

    import logging

    from maxo import Bot
    from maxo.errors import MaxBotForbiddenError, MaxBotTooManyRequestsError

    async def notify(bot: Bot, chat_id: int) -> None:
        try:
            await bot.send_message(chat_id=chat_id, text="Заказ готов")
        except MaxBotForbiddenError:
            logging.warning("Нет доступа к чату %s", chat_id)
        except MaxBotTooManyRequestsError as exc:
            logging.warning("Превышен лимит запросов, код MAX %s", exc.code)
            raise

Ошибки сети и разбора ответа
----------------------------

- ``MaxBotNetworkError`` сообщает о сбое сети. Его подкласс
  ``MaxBotTimeoutError`` означает, что истёк таймаут. Прежде чем повторить
  отправку, учтите, что сервер мог уже принять сообщение.
- ``MaxBotRequestError`` возникает, например, при неверном URL или цикле
  перенаправлений. До повторного запроса исправьте причину ошибки.
- Когда данные ответа не соответствуют модели, ``adaptix`` может вызвать
  ``adaptix.load_error.LoadError``. Это отдельная иерархия исключений.
  При ошибке загрузки списка ``GetUpdates`` разбирает события по одному,
  записывает предупреждение для каждого неразобранного события и пропускает его.

Как исключение попадает в роутер
--------------------------------

При обработке обёртки ``MaxoUpdate`` диспетчер запускает ``ErrorMiddleware``.
Если из фильтра, мидлвари или обработчика выходит исключение, диспетчер
передаёт в роутеры :class:`~maxo.routing.events.ErrorEvent`.

- ``event.exception`` и ``event.error`` указывают на одно исключение.
- ``event.event`` - исходное событие, например ``MessageCreated``.
- ``event.update`` - обёртка ``MaxoUpdate``, у неё есть маркер ``marker``
  и само событие ``update``.
- Бот передаётся из контекста в аргумент ``bot: Bot``. У самого
  ``ErrorEvent`` свойства ``bot`` нет.

Если ни один обработчик ошибки не подошёл, ``feed_update`` пробросит
исключение. Метод ``feed_max_update``, который вызывает поллер, запишет
его в журнал и вернёт ``UNHANDLED``. Исключения из :doc:`сигналов <signals>`
запуска и остановки доходят до вызывающего кода напрямую.

Фильтрация ошибок
-----------------

``ExceptionTypeFilter`` проверяет тип исключения, включая подклассы.
Для точного совпадения передайте ``use_subclass=False``. Тип исходного
события проверяйте отдельно. Например, ответить текстом можно на
``MessageCreated``, но у ``BotStarted`` нет метода ``answer_text``.

.. code-block:: python

    import logging

    from maxo import Bot, Router
    from maxo.routing.events import ErrorEvent
    from maxo.routing.filters import ExceptionTypeFilter
    from maxo.routing.sentinels import SkipHandler
    from maxo.types import BaseUpdate, MessageCreated

    router = Router()

    class InvalidQuantity(ValueError):
        pass

    @router.message_created()
    async def order(update: MessageCreated) -> None:
        if not (update.text or "").isdecimal():
            raise InvalidQuantity
        await update.answer_text("Количество принято")

    @router.error(ExceptionTypeFilter(InvalidQuantity))
    async def invalid_quantity(
        event: ErrorEvent[InvalidQuantity, BaseUpdate],
        bot: Bot,
    ) -> None:
        if not isinstance(event.event, MessageCreated):
            raise SkipHandler
        logging.info("Бот %s получил неверное количество", (await bot.me()).user_id)
        await event.event.answer_text("Введите количество цифрами")

``ExceptionMessageFilter`` проверяет начало строки ``str(event.exception)``
регулярным выражением и сохраняет совпадение в ``ctx["match_exception"]``.
Общий обработчик ``@router.error()`` регистрируйте после более узких.

См. также :ref:`bot-client-migration` и :doc:`handlers`.

Справочник исключений
---------------------

.. automodule:: maxo.errors
   :members:
   :undoc-members:
   :show-inheritance:
