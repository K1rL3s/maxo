Клавиатуры и вложения
=====================

``KeyboardBuilder`` собирает кнопки в ряды. Передавайте результат
``build()`` в параметр ``keyboard`` у :doc:`фасада <../event-handling/facades>`.
В примере команда ``/menu`` показывает две кнопки в первом ряду и ссылку во втором.

.. code-block:: python

    from maxo import Router
    from maxo.routing.filters import Command, SyncFilter
    from maxo.types import MessageCallback, MessageCreated
    from maxo.utils.builders import KeyboardBuilder

    router = Router()

    @router.message_created(Command("menu"))
    async def menu(update: MessageCreated) -> None:
        keyboard = (
            KeyboardBuilder()
            .add_callback(text="Подтвердить", payload="confirm")
            .add_message(text="Помощь")
            .add_link(text="Документация", url="https://maxo.readthedocs.io/")
            .adjust(2, 1)
        )
        await update.answer_text("Выберите действие", keyboard=keyboard.build())

    @router.message_callback(SyncFilter(lambda event: event.payload == "confirm"))
    async def confirm(update: MessageCallback) -> None:
        await update.callback_answer("Подтверждено")

``add_callback`` передаёт строку ``payload`` в событие ``MessageCallback``.
Для нескольких полей используйте :doc:`фильтр Payload <../event-handling/filters>`.
Кнопка ``add_message`` отправляет свой текст как обычное сообщение.
Для неё регистрируйте ``@router.message_created(...)``.

Метод ``adjust(2, 1)`` помещает две кнопки в первый ряд, а остальные
раскладывает по одной. Если передать ``repeat=True``, размеры рядов будут
чередоваться до конца списка.
``row(...)`` начинает новый ряд, ``attach(other)`` добавляет ряды из другого
конструктора. Результат ``build()`` можно менять независимо от конструктора.

Как передать клавиатуру в Bot API
---------------------------------

У ``bot.send_message`` клавиатура входит в ``attachments``.
``AttachmentRequestBuilder`` собирает список вложений, в который можно
добавить клавиатуру, изображение по токену или ссылку с превью.

.. code-block:: python

    from maxo import Bot
    from maxo.utils.builders import AttachmentRequestBuilder, KeyboardBuilder

    async def send_product(bot: Bot, chat_id: int, photo_token: str) -> None:
        buttons = KeyboardBuilder().add_message(text="Заказать").build()
        attachments = (
            AttachmentRequestBuilder()
            .add_image(token=photo_token)
            .add_inline_keyboard(buttons)
            .build()
        )
        await bot.send_message(
            chat_id=chat_id,
            text="Товар в наличии",
            attachments=[*attachments],
        )

Если файл ещё не загружен, см. :doc:`upload_media`. Для ссылки с превью
есть также :doc:`hide_link <link>`.

Справочник
----------

.. autoclass:: maxo.utils.builders.KeyboardBuilder
   :members:
   :undoc-members:

.. autoclass:: maxo.utils.builders.AttachmentRequestBuilder
   :members:
   :undoc-members:
