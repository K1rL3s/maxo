Фильтры
=======

Фильтры в **maxo** позволяют отсеивать события, которые вы хотите обрабатывать. Это один из ключевых механизмов маршрутизации.
Вместо того чтобы писать один большой ``if/else`` внутри обработчика, вы декларируете условия срабатывания прямо в декораторе.

.. code-block:: python

    from maxo.routing.ctx import Ctx
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    @dispatcher.message_created(Command("start"))
    async def start(update: MessageCreated, ctx: Ctx):
        ...

Встроенные фильтры
------------------

**maxo** поставляется с набором готовых фильтров в ``maxo.routing.filters``
(постоянный алиас для портирования с ``aiogram`` - ``maxo.filters``):

- ``Command`` - проверяет команду (например, ``/start`` или ``/help``) и кладёт
  разобранную команду в ``ctx["command"]`` как ``CommandObject``. Упоминание
  бота понимает в обеих формах: ``/start@bot`` и ``@bot /start``, вторую
  подставляет автодополнение в группах. Если у сообщения нет своего текста,
  берётся текст пересланного сообщения; ответ на сообщение с командой
  командой не считается.
- ``CommandStart`` - то же самое, но сразу для ``/start``.
- ``StateFilter`` - фильтрует по текущему состоянию FSM (например, ``StateFilter(MyStates.waiting_name)``).
- ``Payload`` (алиас ``CallbackData``) - типизированный payload инлайн-кнопки (см. ниже).
- ``DeeplinkFilter`` отклоняет событие ``BotStarted``, если поле ``payload``
  пустое или отсутствует. При успехе фильтр записывает значение в ``ctx``
  под ключами ``deeplink``, ``payload`` и ``args``. Если при создании
  :doc:`диплинка <../utils/link>` вы передали ``encode=True`` в функцию
  ``maxo.utils.deeplink.create_deep_link``, укажите в фильтре
  ``deep_link_encoded=True``. Тогда в ``ctx`` попадёт уже декодированная строка.
- ``ChatAdminPermissionFilter`` - проверяет права бота в апдейте
  ``BotAdminPermissionsChanged`` (см. ниже).
- ``ExceptionTypeFilter`` и ``ExceptionMessageFilter`` - для обработчиков ошибок,
  см. :doc:`errors`.
- ``SyncFilter`` - оборачивает синхронную функцию-предикат, чтобы её можно было использовать как фильтр (см. ниже).
- ``AlwaysTrueFilter`` пропускает любое событие, ``AlwaysFalseFilter``
  отклоняет все события. Оба оставляют ``ctx`` без изменений.
- ``AndFilter`` и ``OrFilter`` (алиасы ``and_f`` и ``or_f``) объединяют несколько
  фильтров, как операторы ``&`` и ``|``. ``InvertFilter`` (алиас ``invert_f``)
  принимает один фильтр и инвертирует его результат, как оператор ``~``.
- ``BaseFilter`` - база для своих фильтров (см. ниже).

``MagicFilter`` лежит отдельно, в ``maxo.integrations.magic_filter``, потому что
требует дополнительной зависимости ``maxo[magic_filter]``.

Комбинирование (Логические операции)
------------------------------------

Вы можете комбинировать фильтры с помощью логических операторов ``&`` (И), ``|`` (ИЛИ) и ``~`` (НЕ).

.. code-block:: python

    from magic_filter import F

    from maxo.integrations.magic_filter import MagicFilter
    from maxo.types import MessageCreated

    # Обработка команды /admin ИЛИ сообщения с текстом "secret"
    @dispatcher.message_created(Command("admin") | MagicFilter(F.text == "secret"))
    async def admin_area(update: MessageCreated):
        ...

Несколько фильтров через запятую (И)
------------------------------------

При регистрации обработчика можно передать сразу несколько фильтров через
запятую. Они автоматически объединяются по правилу ``И`` (эквивалент ``&``),
поэтому обработчик сработает только если сработали все переданные фильтры.

.. code-block:: python

    from magic_filter import F

    from maxo.integrations.magic_filter import MagicFilter
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    # Эти две регистрации эквивалентны
    @dispatcher.message_created(Command("start"), MagicFilter(F.text == "hello"))
    async def start(update: MessageCreated):
        ...

    @dispatcher.message_created(Command("start") & MagicFilter(F.text == "hello"))
    async def start_explicit(update: MessageCreated):
        ...

То же самое работает и для методов ``handler`` и ``register``:

.. code-block:: python

    dispatcher.message_created.handler(
        start,
        Command("start"),
        MagicFilter(F.text == "hello"),
    )
    dispatcher.message_created.register(
        start,
        Command("start"),
        MagicFilter(F.text == "hello"),
    )
    dispatcher.message_created.filter(
        Command("start"),
        MagicFilter(F.text == "hello"),
    )

Magic Filter
------------

Библиотека интегрирована с ``magic_filter``. Это позволяет писать выразительные условия прямо в коде, обращаясь к атрибутам обновления через объект ``F``.

.. code-block:: python

    from magic_filter import F

    from maxo.integrations.magic_filter import MagicFilter
    from maxo.routing.ctx import Ctx
    from maxo.types import MessageCreated

    # Сработает, если текст сообщения равен "hello"
    @dispatcher.message_created(MagicFilter(F.text == "hello"))
    async def hello(update: MessageCreated, ctx: Ctx):
        ...

    # Сработает, если у отправителя имя "Kirill"
    @dispatcher.message_created(MagicFilter(F.message.sender.first_name == "Kirill"))
    async def kirill_handler(update: MessageCreated, ctx: Ctx):
        ...

.. warning::

    При объединении сравнений через ``|`` или ``&`` каждое сравнение нужно
    заключать в скобки. Побитовые операторы имеют более высокий приоритет,
    чем ``==``.

    .. code-block:: python

        # Неправильно: Python сначала вычислит "hello" | F.text
        F.text == "hello" | F.text == "hi"

        # Правильно
        (F.text == "hello") | (F.text == "hi")

        # Для нескольких допустимых значений короче использовать in_
        F.text.in_({"hello", "hi"})

Payload (типизированный callback)
---------------------------------

``Payload`` описывает данные инлайн-кнопки как датакласс: ``pack()`` собирает их
в строку payload, а фильтр ``Payload.filter()`` разбирает строку обратно и кладёт
готовый объект в ``ctx["payload"]``. Для привычек из ``aiogram`` есть алиас
``CallbackData``.

.. code-block:: python

    from maxo.routing.filters import Payload
    from maxo.types import MessageCallback, MessageCreated
    from maxo.utils.builders import KeyboardBuilder

    class ItemPayload(Payload, prefix="item"):
        item_id: int
        action: str

    @dispatcher.message_created()
    async def show_item(update: MessageCreated) -> None:
        keyboard = (
            KeyboardBuilder()
            .add_callback(
                text="Купить",
                payload=ItemPayload(item_id=1, action="buy").pack(),
            )
            .build()
        )
        await update.answer_text("Товар", keyboard=keyboard)

    @dispatcher.message_callback(ItemPayload.filter())
    async def on_item(update: MessageCallback, payload: ItemPayload) -> None:
        await update.callback_answer(f"{payload.action}: {payload.item_id}")

``prefix`` обязателен и не должен содержать разделитель (по умолчанию ``":"``,
меняется параметром ``sep``). Поля упаковываются в том же порядке, в каком
объявлены; поддерживаются ``int``, ``str``, ``float``, ``bool``, ``Decimal``,
``Fraction``, ``UUID``, ``Enum`` и их nullable-варианты. Собранный payload
ограничен 1024 байтами - при превышении ``pack()`` кидает ``ValueError``.

В ``filter()`` можно передать дополнительный фильтр, который получит уже
разобранный payload из ``ctx``:

.. code-block:: python

    from magic_filter import F

    from maxo.integrations.magic_filter import MagicData

    # MagicData смотрит в ctx, где уже лежит разобранный payload
    @dispatcher.message_callback(
        ItemPayload.filter(MagicData(F.payload.action == "buy")),
    )
    async def on_buy(update: MessageCallback, payload: ItemPayload) -> None:
        ...

Права бота-администратора
-------------------------

``ChatAdminPermissionFilter`` пропускает апдейт ``BotAdminPermissionsChanged``,
только если боту выданы **все** перечисленные права. Для «хотя бы одного из»
объединяйте фильтры через ``|``.

.. code-block:: python

    from maxo.enums import ChatAdminPermission
    from maxo.routing.filters import ChatAdminPermissionFilter
    from maxo.types import BotAdminPermissionsChanged

    @dispatcher.bot_admin_permissions_changed(
        ChatAdminPermissionFilter(
            ChatAdminPermission.WRITE,
            ChatAdminPermission.PIN_MESSAGE,
        ),
    )
    async def can_post_and_pin(update: BotAdminPermissionsChanged):
        ...

    @dispatcher.bot_admin_permissions_changed(
        ChatAdminPermissionFilter(ChatAdminPermission.EDIT)
        | ChatAdminPermissionFilter(ChatAdminPermission.DELETE),
    )
    async def can_edit_or_delete(update: BotAdminPermissionsChanged):
        ...

Устаревшие названия прав фильтр приводит к текущим, поэтому
``ChatAdminPermission.WRITE`` сработает и когда MAX пришлёт
``post_edit_delete_message``. То же для пар ``edit_message`` - ``edit`` и
``delete_message`` - ``delete``.

Если бот больше не администратор (``is_admin`` ложно), фильтр не срабатывает,
даже когда в апдейте пришёл список прав.

SyncFilter (синхронные предикаты)
---------------------------------

Фильтры в **maxo** асинхронные, поэтому обычную синхронную функцию или лямбду нельзя передать в декоратор напрямую.
``SyncFilter`` оборачивает синхронный предикат ``Callable[[Update], bool]`` и зовёт его в асинхронном ``__call__``.

.. code-block:: python

    from maxo.routing.filters import SyncFilter
    from maxo.types import MessageCreated

    @dispatcher.message_created(SyncFilter(lambda u: u.message.body.text == "ping"))
    async def ping(update: MessageCreated):
        ...

По умолчанию ошибка предиката трактуется как ``False`` (флаг ``exceptions_as_false``), чтобы битый предикат не ронял обработку апдейта.
Для блокирующих функций передайте ``run_in_thread=True`` - вызов уйдёт в ``asyncio.to_thread``.
Операторы ``& | ~`` наследуются от ``BaseFilter``.

Создание своих фильтров
-----------------------

Фильтр - это любой вызываемый объект (callable), принимающий ``update`` и возвращающий ``bool`` (или ``Awaitable[bool]``).
Если фильтру нужно передать данные обработчику, он может сохранить их напрямую в словарь ``ctx``, так как контекст является мутабельным и общим для всего цикла обработки.

.. note::

    Каждый фильтр вычисляется в изоляции: его записи попадают в общий ``ctx``
    только если он вернул ``True``. Это касается и одиночного фильтра, и целой
    цепочки. Если фильтр (или цепочка) не прошёл, его записи отбрасываются и не
    видны следующим хендлерам и роутерам.

    Изоляция работает на уровне ключей, поэтому фильтр должен именно
    переприсваивать их (``ctx["command"] = ...``). Копия контекста
    поверхностная: мутация вложенного объекта на месте
    (``ctx["data"].append(...)``) переживёт откат, а удаление ключа
    (``del ctx["command"]``) не применится даже при прохождении фильтра.

    Правила для составных фильтров:

    - ``И`` (``&``, ``AndFilter``) - атомарна: записи всех фильтров цепочки
      применяются только при её полном прохождении, при первом же ``False`` всё
      откатывается.
    - ``ИЛИ`` (``|``, ``OrFilter``) - применяются записи только первой прошедшей
      ветки; записи непрошедших веток отбрасываются.
    - Инверсия (``~``, ``InvertFilter``) - не пропускает записи вложенного
      фильтра, ведь она проходит именно тогда, когда тот не прошёл. Цепочка
      инверсий схлопывается по чётности: ``~~f`` равнозначна самому ``f`` и
      переносит его записи в ``ctx``, а ``~~~f`` - обычной ``~f``.

.. code-block:: python

    from maxo.routing.ctx import Ctx
    from maxo.routing.filters import BaseFilter
    from maxo.types import MessageCreated

    class MyFilter(BaseFilter[MessageCreated]):
        async def __call__(self, update: MessageCreated, ctx: Ctx) -> bool:
            return update.message.body.text == "foo"

Пример: фильтр с параметром и пробросом данных
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Фильтр может принимать аргументы конструктора и складывать промежуточные вычисления в ``ctx``:

.. code-block:: python

    from maxo.routing.ctx import Ctx
    from maxo.routing.filters import BaseFilter
    from maxo.types import MessageCreated

    class MinLengthFilter(BaseFilter[MessageCreated]):
        """Пропускает сообщения длиннее min_length символов."""

        def __init__(self, min_length: int):
            self.min_length = min_length

        async def __call__(self, update: MessageCreated, ctx: Ctx) -> bool:
            text = update.message.body.text or ""
            if len(text) >= self.min_length:
                # Сохраняем вычисленное значение в контекст
                ctx["text_length"] = len(text)
                return True
            return False

    @router.message_created(MinLengthFilter(10))
    async def long_message_handler(
        update: MessageCreated,
        ctx: Ctx,
        text_length: int,
    ):
        await update.answer_text(f"Длинное сообщение! ({text_length} символов)")

Разобранная команда
-------------------

Когда срабатывает фильтр ``Command``, обработчик может получить
:class:`~maxo.routing.filters.CommandObject` через параметр ``command``.
В примере команда ``/length`` считает символы в аргументе.

.. code-block:: python

    from maxo import Router
    from maxo.routing.filters import Command, CommandObject
    from maxo.types import MessageCreated

    router = Router()

    @router.message_created(Command("length"))
    async def length(update: MessageCreated, command: CommandObject) -> None:
        if command.args is None:
            await update.answer_text("Добавьте текст после команды")
            return
        await update.answer_text(str(len(command.args)))

Для сообщения ``@bot /length два слова`` фильтр выделит префикс ``/`` (``prefix``),
имя команды ``length`` (``command``) и весь остаток строки ``два слова`` (``args``).
В ``mention`` попадёт ``bot`` без знака ``@``, а ``mentioned`` вернёт ``True``.
Если у бота задан ``username``, по умолчанию фильтр сверяет с ним упоминание
без учёта регистра. При несовпадении обработчик не сработает.
Свойство ``text`` собирает команду заново и ставит упоминание после имени
команды (``/length@bot два слова``).

Без упоминания ``mention`` равен ``None``, без аргументов ``args`` равен ``None``.
Если фильтр принял команду по регулярному выражению, ``regexp_match``
содержит результат ``re.Pattern.match()``. В остальных случаях там ``None``.

API фильтров
------------

.. automodule:: maxo.routing.filters
   :members:
   :imported-members:
   :exclude-members: CommandObject, ExceptionTypeFilter, StateFilter, commands,
                     ignore_case, ignore_mention, magic, prefix

.. autoclass:: CommandObject
   :members:

.. py:class:: ExceptionTypeFilter(*errors, use_subclass=True)

   Передайте один или несколько классов исключений. По умолчанию фильтр
   принимает и их подклассы. Для точного совпадения укажите ``use_subclass=False``.

.. py:class:: StateFilter(*states)

   Передайте хотя бы одно состояние. Фильтр пропустит событие, если текущее
   состояние совпадёт с любым из указанных. ``None`` означает отсутствие состояния.
