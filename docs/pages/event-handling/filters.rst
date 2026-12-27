Фильтры
=======

Фильтр определяет, подходит ли событие обработчику. Например, ``Command``
пропустит только сообщения с указанной командой.

.. code-block:: python

    from maxo import Dispatcher
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    dispatcher = Dispatcher()

    @dispatcher.message_created(Command("start"))
    async def start(update: MessageCreated) -> None:
        await update.answer_text("Добро пожаловать!")

Встроенные фильтры
------------------

**maxo** поставляется с набором готовых фильтров в ``maxo.routing.filters``
(постоянный алиас для портирования с ``aiogram`` - ``maxo.filters``):

- ``Command`` - проверяет команду (например, ``/start`` или ``/help``) и кладёт
  разобранную команду в ``ctx["command"]`` как ``CommandObject``. Упоминание
  бота понимает в обеих формах: ``/start@bot`` и ``@bot /start``, вторую
  подставляет автодополнение в группах. Если у сообщения нет своего текста,
  фильтр проверяет текст пересланного сообщения. В ответах он игнорирует
  команды из сообщения, на которое ответил пользователь.
- ``CommandStart`` - то же самое, но сразу для ``/start``.
- ``StateFilter`` - фильтрует по текущему состоянию FSM (например, ``StateFilter(MyStates.waiting_name)``).
- ``Payload`` (алиас ``CallbackData``) - типизированный payload инлайн-кнопки (см. ниже).
- ``DeeplinkFilter`` - диплинк в ``BotStarted``; значение попадает в ``ctx`` под
  ключами ``deeplink``, ``payload`` и ``args``.
- ``ChatAdminPermissionFilter`` - проверяет права бота в апдейте
  ``BotAdminPermissionsChanged`` (см. ниже).
- ``ExceptionTypeFilter`` и ``ExceptionMessageFilter`` - для обработчиков ошибок,
  см. :doc:`errors`.
- ``SyncFilter`` - оборачивает синхронную функцию-предикат, чтобы её можно было использовать как фильтр (см. ниже).
- ``AlwaysTrueFilter`` и ``AlwaysFalseFilter`` - заглушки, удобные в тестах.
- ``AndFilter``, ``OrFilter``, ``InvertFilter`` и функции ``and_f``, ``or_f``,
  ``invert_f`` - то же, что операторы ``&``, ``|`` и ``~``.
- ``BaseFilter`` - база для своих фильтров (см. ниже).

Перед запуском примеров с ``MagicFilter`` и ``MagicData`` выполните
``pip install "maxo[magic_filter]"``. Оба фильтра импортируются из
``maxo.integrations.magic_filter``.

Комбинирование (Логические операции)
------------------------------------

Вы можете комбинировать фильтры с помощью логических операторов ``&`` (И), ``|`` (ИЛИ) и ``~`` (НЕ).

.. code-block:: python

    from magic_filter import F

    from maxo import Dispatcher
    from maxo.integrations.magic_filter import MagicFilter
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    dispatcher = Dispatcher()

    @dispatcher.message_created(Command("admin") | MagicFilter(F.text == "secret"))
    async def admin_area(update: MessageCreated) -> None:
        await update.answer_text("Команда или ключевое слово получены")

Несколько фильтров через запятую (И)
------------------------------------

Все переданные условия должны выполниться. Фильтры проверяются слева
направо. В примере ``Command`` разбирает команду, а ``MagicData`` читает её
аргументы из контекста. Обработчик сработает на ``/start hello``.
Сообщения ``hello`` и ``/start`` по отдельности не подойдут.

.. code-block:: python

    from magic_filter import F

    from maxo import Dispatcher
    from maxo.integrations.magic_filter import MagicData
    from maxo.routing.filters import Command
    from maxo.types import MessageCreated

    dispatcher = Dispatcher()

    @dispatcher.message_created(Command("start"), MagicData(F.command.args == "hello"))
    async def start(update: MessageCreated) -> None:
        await update.answer_text("Привет!")

Условие можно записать и как
``Command("start") & MagicData(F.command.args == "hello")``.
Чтобы зарегистрировать функцию без декоратора, передайте её первым
аргументом в ``handler`` или его алиас ``register``.

.. code-block:: python

    dispatcher.message_created.handler(
        start,
        Command("start"),
        MagicData(F.command.args == "hello"),
    )

Magic Filter
------------

В ``MagicFilter`` выражение после ``F`` обращается к полям события.
Для проверки значения из контекста, как в примере с командой выше,
используйте ``MagicData``.

.. code-block:: python

    from magic_filter import F

    from maxo import Dispatcher
    from maxo.integrations.magic_filter import MagicFilter
    from maxo.types import MessageCreated

    dispatcher = Dispatcher()

    @dispatcher.message_created(MagicFilter(F.text == "hello"))
    async def hello(update: MessageCreated) -> None:
        await update.answer_text("Привет!")

    @dispatcher.message_created(MagicFilter(F.message.sender.first_name == "Kirill"))
    async def kirill_handler(update: MessageCreated) -> None:
        await update.answer_text("Привет, Кирилл!")

При объединении сравнений через ``|`` или ``&`` каждое сравнение заключайте
в скобки. У побитовых операторов приоритет выше, чем у ``==``.
Условие ``(F.text == "hello") | (F.text == "hi")`` можно записать короче
через ``F.text.in_({"hello", "hi"})``.

Payload (типизированный callback)
---------------------------------

``Payload`` описывает данные инлайн-кнопки как датакласс: ``pack()`` собирает их
в строку payload, а фильтр ``Payload.filter()`` разбирает строку обратно и кладёт
готовый объект в ``ctx["payload"]``. Для привычек из ``aiogram`` есть алиас
``CallbackData``.

.. code-block:: python

    from maxo import Dispatcher
    from maxo.routing.filters import Payload
    from maxo.types import MessageCallback, MessageCreated
    from maxo.utils.builders import KeyboardBuilder

    dispatcher = Dispatcher()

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

Чтобы обработать только покупку, замените обработчик ``on_item`` из примера
выше. Дополнительный фильтр в ``filter()`` получит уже разобранный payload
из ``ctx``.

.. code-block:: python

    from magic_filter import F

    from maxo.integrations.magic_filter import MagicData

    @dispatcher.message_callback(
        ItemPayload.filter(MagicData(F.payload.action == "buy")),
    )
    async def on_buy(update: MessageCallback, payload: ItemPayload) -> None:
        await update.callback_answer(f"Выбран товар {payload.item_id}")

Права бота-администратора
-------------------------

``ChatAdminPermissionFilter`` пропускает апдейт ``BotAdminPermissionsChanged``,
только если боту выданы **все** перечисленные права. Для «хотя бы одного из»
объединяйте фильтры через ``|``.

.. code-block:: python

    from maxo import Dispatcher
    from maxo.enums import ChatAdminPermission
    from maxo.routing.filters import ChatAdminPermissionFilter
    from maxo.types import BotAdminPermissionsChanged

    dispatcher = Dispatcher()

    @dispatcher.bot_admin_permissions_changed(
        ChatAdminPermissionFilter(
            ChatAdminPermission.WRITE,
            ChatAdminPermission.PIN_MESSAGE,
        ),
    )
    async def can_post_and_pin(update: BotAdminPermissionsChanged) -> None:
        print("Разрешены публикация и закрепление", update.chat_id)

    @dispatcher.bot_admin_permissions_changed(
        ChatAdminPermissionFilter(ChatAdminPermission.EDIT)
        | ChatAdminPermissionFilter(ChatAdminPermission.DELETE),
    )
    async def can_edit_or_delete(update: BotAdminPermissionsChanged) -> None:
        print("Разрешены изменение или удаление", update.chat_id)

Устаревшие названия прав фильтр приводит к текущим, поэтому
``ChatAdminPermission.WRITE`` сработает и когда MAX пришлёт
``post_edit_delete_message``. То же для пар ``edit_message`` - ``edit`` и
``delete_message`` - ``delete``.

Если бот больше не администратор (``is_admin`` ложно), фильтр не срабатывает,
даже когда в апдейте пришёл список прав.

SyncFilter (синхронные предикаты)
---------------------------------

Фильтры в **maxo** асинхронные. Чтобы использовать синхронную функцию
или лямбду типа ``Callable[[Update], bool]``, оберните её в ``SyncFilter``.

.. code-block:: python

    from maxo import Dispatcher
    from maxo.routing.filters import SyncFilter
    from maxo.types import MessageCreated

    dispatcher = Dispatcher()

    @dispatcher.message_created(SyncFilter(lambda update: update.text == "ping"))
    async def ping(update: MessageCreated) -> None:
        await update.answer_text("pong")

Если функция выбросит исключение, по умолчанию фильтр вернёт ``False``.
Чтобы передать исключение дальше, укажите ``exceptions_as_false=False``.
Для блокирующих функций передайте ``run_in_thread=True``. Тогда фильтр
вызовет функцию в отдельном потоке через ``asyncio.to_thread``.
Как и другие наследники ``BaseFilter``, ``SyncFilter`` поддерживает операторы
``&``, ``|`` и ``~``.

Создание своих фильтров
-----------------------

Фильтр - асинхронная функция или объект с асинхронным методом ``__call__``.
Он получает ``update`` и ``ctx``, возвращает ``bool`` и может записать в ``ctx``
данные для обработчика. Для синхронного условия по одному событию
используйте ``SyncFilter``.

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

    from maxo import Ctx
    from maxo.routing.filters import BaseFilter
    from maxo.types import MessageCreated

    class MyFilter(BaseFilter[MessageCreated]):
        async def __call__(self, update: MessageCreated, ctx: Ctx) -> bool:
            return update.message.body.text == "foo"

Пример: фильтр с параметром и пробросом данных
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Фильтр может принимать аргументы конструктора и складывать промежуточные вычисления в ``ctx``:

.. code-block:: python

    from maxo import Ctx, Router
    from maxo.routing.filters import BaseFilter
    from maxo.types import MessageCreated

    router = Router()

    class MinLengthFilter(BaseFilter[MessageCreated]):
        def __init__(self, min_length: int) -> None:
            self.min_length = min_length

        async def __call__(self, update: MessageCreated, ctx: Ctx) -> bool:
            text = update.text or ""
            if len(text) >= self.min_length:
                ctx["text_length"] = len(text)
                return True
            return False

    @router.message_created(MinLengthFilter(10))
    async def long_message_handler(
        update: MessageCreated,
        text_length: int,
    ) -> None:
        await update.answer_text(f"Длинное сообщение! ({text_length} символов)")
