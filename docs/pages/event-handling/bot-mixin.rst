Бот внутри типов (FacadeMaxoType)
=================================

Обработчик нового сообщения может вызвать ``await update.answer_text("Привет")``,
поскольку ``MessageCreated`` хранит ссылку на бота. У типов ``User``, ``Chat``,
методов API и ``BotDefaults`` такой ссылки нет.

.. list-table::
   :header-rows: 1

   * - Класс
     - Бот
     - Кто наследует
   * - ``MaxoType``
     - нет
     - все типы API, методы, конфиги
   * - ``FacadeMaxoType``
     - поле ``_bot``, свойство ``bot``, метод ``as_``
     - ``MaxUpdate`` (все апдейты), ``Message``, ``CommentMessage``

Свойство ``bot``
----------------

Возвращает :class:`~maxo.Bot`. Если бот не привязан, кидает
:class:`~maxo.errors.AttributeIsEmptyError`:

.. code-block:: python

    from maxo.errors import AttributeIsEmptyError

    try:
        _ = message.bot
    except AttributeIsEmptyError:
        print("Бот не привязан")

У типов без бота свойства нет: ``user.bot`` упадёт с обычным ``AttributeError``.

Как бот попадает в объект
-------------------------

Обычно привязывать бота вручную не нужно:

- ``Bot.call_method`` привязывает бота ко вложенным сообщениям в ответе API.
  Например, ``bot.send_message`` возвращает ``SendMessageResult``.
  Для редактирования нужен объект ``result.message``.
- ``Dispatcher.feed_update`` привязывает переданного бота к апдейту и
  вложенным сообщениям до вызова хендлеров.

.. code-block:: python

    from maxo import Bot

    async def send_and_edit(bot: Bot, chat_id: int) -> None:
        result = await bot.send_message(chat_id=chat_id, text="Черновик")
        await result.message.edit_message(text="Готово")

При загрузке из словаря через ``get_retort().load(...)`` объект остаётся
без бота. См. :ref:`bot-client-migration`.

Вручную бота привязывает ``as_(bot)``. Он проставляет бота объекту и всем
вложенным ``FacadeMaxoType`` (например, сообщению внутри апдейта) и
возвращает сам объект:

.. code-block:: python

    from maxo import Bot
    from maxo.serialization import get_retort
    from maxo.types import MessageCreated

    def load_update(data: dict[str, object], bot: Bot) -> MessageCreated:
        update = get_retort().load(data, MessageCreated).as_(bot)
        assert update.message.bot is bot
        return update

То же для любого объекта, например списка, делает :func:`~maxo.types.bind_bot`.

Бот - поле датакласса, поэтому копии его сохраняют:

.. code-block:: python

    import dataclasses

    copied = dataclasses.replace(update, user_locale="ru")
    assert copied.bot is bot

Реторта поле ``_bot`` не читает и не пишет: в JSON его нет ни при загрузке,
ни при выгрузке. Сравнение ``==`` и ``repr`` его тоже не учитывают.

Для выгрузки данных сообщения в формате MAX API используйте
``get_retort().dump(message)``. Вызов ``dataclasses.asdict(message)`` пытается
глубоко скопировать привязанного бота вместе с HTTP-клиентом и может завершиться
с ``TypeError``.

.. code-block:: python

    from maxo.serialization import get_retort

    data = get_retort().dump(message)

Собственный тип с ботом
-----------------------

Наследуйте от ``FacadeMaxoType``:

.. code-block:: python

    from maxo.types import FacadeMaxoType

    class UserProfile(FacadeMaxoType):
        user_id: int
        name: str

        async def notify(self, text: str) -> None:
            await self.bot.send_message(user_id=self.user_id, text=text)

    profile = UserProfile(user_id=1, name="Alice").as_(bot)
    await profile.notify("Привет!")

API
---

.. autoclass:: maxo.types.FacadeMaxoType
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:

.. autoclass:: maxo.types.MaxoType
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:
