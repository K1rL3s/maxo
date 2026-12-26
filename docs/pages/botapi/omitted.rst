Omitted
=======

``Omitted()`` означает, что поле пропущено. В теле запроса ``None``
превращается в JSON ``null``. В параметрах строки запроса maxo пропускает и
``None``, и ``Omitted()``. Как сервер обработает пустое значение, зависит от
метода и поля.

Как проверить запрос
--------------------

С помощью ``get_retort().dump()`` можно увидеть тело и параметры запроса
до применения настроек бота. Этот пример запускается без сети.

.. code-block:: python

    from maxo.methods import GetUpdates, SendMessage
    from maxo.serialization import get_retort

    retort = get_retort()
    message = SendMessage(chat_id=42, text="Привет")
    assert retort.dump(message) == {
        "query": {"chat_id": 42},
        "body": {"attachments": None, "link": None, "text": "Привет"},
    }

    plain = SendMessage(chat_id=42, text="Привет", format=None)
    assert retort.dump(plain)["body"]["format"] is None
    assert retort.dump(GetUpdates(marker=None)) == {"query": {}}

У ``SendMessage`` поля ``attachments`` и ``link`` по умолчанию равны ``None``.
Поля ``format`` и ``notify`` по умолчанию равны ``Omitted()``, поэтому в первом
словаре они отсутствуют.

Настройки бота и фасады
-----------------------

Перед отправкой ``Bot.call_method`` заполняет пропущенные ``format`` и
``disable_link_preview`` из ``BotDefaults`` у методов, которые поддерживают эти
параметры. По умолчанию ``text_format=None``, а ``disable_link_preview=Omitted()``.

.. code-block:: python

    from maxo import Bot
    from maxo.bot.defaults import BotDefaults
    from maxo.enums import TextFormat

    async def send_examples(token: str, chat_id: int) -> None:
        defaults = BotDefaults(text_format=TextFormat.HTML, disable_link_preview=True)
        async with Bot(token, defaults=defaults) as bot:
            await bot.send_message(chat_id=chat_id, text="<b>Заголовок</b>")
            await bot.send_message(
                chat_id=chat_id,
                text="Пример тега <b>",
                format=None,
                disable_link_preview=False,
            )

Первое сообщение использует HTML. Во втором явные ``None`` и ``False``
отменяют настройки бота для этого вызова. У :doc:`фасадов <../event-handling/facades>`
есть собственные значения по умолчанию. Например, ``update.answer_text("Привет")``
передаёт ``notify=True``.

Редактирование сообщения
------------------------

При вызове ``bot.edit_message`` пропущенные ``attachments`` и ``text``
получают значение ``None``. По контракту ``EditMessage`` это сохраняет
прежние вложения и текст. Чтобы убрать все вложения, передайте пустой список.
Чтобы убрать текст, передайте пустую строку.

.. code-block:: python

    from maxo.methods import EditMessage
    from maxo.serialization import get_retort

    edit = EditMessage(message_id="mid.1", text="Новый текст")
    clear = EditMessage(message_id="mid.1", attachments=[])
    assert get_retort().dump(edit)["body"]["attachments"] is None
    assert get_retort().dump(clear)["body"]["attachments"] == []

При редактировании через ``message.edit_message()`` фасад подставляет
текущий текст, если вы передали ``text=None``. Клавиатура тоже входит в
список вложений. Пустой список удалит и её.

Модуль maxo.omit
----------------

Аннотация ``Omittable[T]`` означает ``T | Omitted``. Если поле допускает
ещё и ``None``, его тип записывают как ``Omittable[T | None]``.
Функции из ``maxo.omit`` сужают тип при проверке.

.. list-table::
   :header-rows: 1

   * - Значение
     - ``is_omitted``
     - ``is_not_omitted``
     - ``is_defined``
     - ``is_not_defined``
   * - ``Omitted()``
     - True
     - False
     - False
     - True
   * - ``None``
     - False
     - True
     - False
     - True
   * - ``False``, ``0``, ``""`` или другое значение
     - False
     - True
     - True
     - False

Поля ответа
-----------

Если поле ``User.last_name`` отсутствует в JSON, в модели останется
``Omitted()``. Если API прислал ``null``, в модели будет ``None``.
Для ``User.username`` оба случая дают ``None``, так как у поля тип
``str | None`` и значение по умолчанию ``None``.

.. code-block:: python

    from maxo.omit import is_omitted
    from maxo.serialization import get_retort
    from maxo.types import User

    fields = {"user_id": 1, "first_name": "Ира", "is_bot": False}
    user = get_retort().load(fields, User)
    assert is_omitted(user.last_name)
    assert user.username is None

    user = get_retort().load({**fields, "last_name": None, "username": None}, User)
    assert user.last_name is None
    assert user.username is None

Свойства ``unsafe_*``
~~~~~~~~~~~~~~~~~~~~~

Если поле обязательно для вашей операции, можно обратиться к
``message.unsafe_sender``. Когда отправитель отсутствует, свойство вызовет
``AttributeIsEmptyError`` из ``maxo.errors``. Если это штатная ситуация,
проверьте ``is_defined(message.sender)`` перед чтением.

.. _message-callback-none:

Колбэк удалённого сообщения
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Поле ``MessageCallback.message`` может быть равно ``None``, если сообщение с
клавиатурой удалили до получения колбэка. Методы ``send_message``, ``answer_text``,
``reply``, ``edit_message``, ``delete_message`` и свойства ``unsafe_message``,
``chat_id`` тогда вызовут ``AttributeIsEmptyError``. Чтобы ответить на само
нажатие, достаточно ``callback_id``.

.. code-block:: python

    from maxo import Router
    from maxo.types import MessageCallback

    router = Router()

    @router.message_callback()
    async def clicked(update: MessageCallback) -> None:
        if update.message is None:
            await update.callback_answer("Сообщение удалено")
            return

        await update.callback_answer()
        await update.answer_text("Кнопка нажата")
