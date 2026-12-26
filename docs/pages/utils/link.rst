Ссылки и диплинки
=================

Запуск бота с параметром
-------------------------

Зная имя бота, вызовите ``create_deep_link``. Для данных с пробелами и
кириллицей передайте ``encode=True``. Функция закодирует их в Base64 URL-safe.

.. code-block:: python

    from maxo.utils.deeplink import create_deep_link, decode_payload, encode_payload

    link = create_deep_link("shop_bot", "start", "order_42")
    assert link == "https://max.ru/shop_bot?start=order_42"

    payload = "заказ 42"
    encoded = create_deep_link("shop_bot", "start", payload, encode=True)
    assert encoded.endswith("?start=" + encode_payload(payload))
    assert decode_payload(encode_payload(payload)) == payload

Без кодирования допустимы латинские буквы, цифры, ``_`` и ``-``.
Длина готового параметра ограничена 128 символами для ``start`` и
512 для ``startapp``. При недопустимом символе или превышении лимита
``create_deep_link`` вызовет ``ValueError``.

Если у вас есть экземпляр ``Bot`` с заданным именем, используйте
``await create_start_link(bot, payload, encode=True)`` или
``await create_startapp_link(bot, payload, encode=True)`` из
``maxo.utils.deeplink``. Оба варианта получают имя через ``await bot.me()``.
Параметр ``startapp`` предназначен для :doc:`мини-приложения <webapp>`.

Как получить параметр
---------------------

Ссылке с ``start`` соответствует событие ``BotStarted``. Для параметра,
созданного с ``encode=True``, включите декодирование в фильтре.

.. code-block:: python

    from maxo import Router
    from maxo.routing.filters import DeeplinkFilter
    from maxo.types import BotStarted

    router = Router()

    @router.bot_started(DeeplinkFilter(deep_link_encoded=True))
    async def start(update: BotStarted, deeplink: str) -> None:
        await update.send_message(f"Вы выбрали {deeplink}", format=None)

Для исходной строки используйте ``DeeplinkFilter()``. Фильтр пропускает
только события с непустым параметром. Он передаёт значение в контекст
под именами ``deeplink``, ``payload`` и ``args``. Обработчик запуска без
параметра регистрируйте после обработчика с фильтром.

Ссылка на сообщение
-------------------

В группах и каналах для ссылки нужен числовой порядковый номер
``message.body.seq``. Строковый ``message.body.mid`` используется в методах
редактирования и удаления. Обратная функция извлекает из ссылки только
``seq``.

.. code-block:: python

    from maxo.utils.link import id_to_message_url, url_to_message_id

    url = id_to_message_url(sequence_id=42, chat_id=123)
    assert url_to_message_id(url) == 42

Для произвольных ссылок используйте ``create_max_link(...)`` с протоколом
``max://`` и ``create_max_http_link(...)`` с основой ``https://max.ru``.

Превью без URL в тексте
-----------------------

``hide_link`` создаёт вложение ``ShareAttachmentRequest``. Передайте его в
``attachments``.

.. code-block:: python

    from maxo.types import MessageCreated
    from maxo.utils.hide_link import hide_link

    async def show_docs(update: MessageCreated) -> None:
        preview = hide_link("https://maxo.readthedocs.io/")
        await update.send_message("Документация", attachments=[preview])

Справочник
----------

.. py:module:: maxo.utils.deeplink

.. autofunction:: maxo.utils.deeplink.create_deep_link

.. autofunction:: maxo.utils.deeplink.create_start_link

.. autofunction:: maxo.utils.deeplink.create_startapp_link

.. autofunction:: maxo.utils.deeplink.encode_payload

.. autofunction:: maxo.utils.deeplink.decode_payload

.. py:module:: maxo.utils.link

.. autofunction:: maxo.utils.link.create_max_link

.. autofunction:: maxo.utils.link.create_max_http_link

.. autofunction:: maxo.utils.link.id_to_message_url

.. autofunction:: maxo.utils.link.url_to_message_id

.. autofunction:: maxo.utils.hide_link.hide_link
